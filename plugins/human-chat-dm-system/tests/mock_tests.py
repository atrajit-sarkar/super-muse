"""Synthetic tests for the human-chat DM system recipe.

Reference sketch only: an in-memory state machine modelling owner
takeover/resume, per-thread claims, exact approval, reconciliation,
retention/deletion, opt-out, rate-limit backoff and permission denial.
No real accounts, credentials or live sends. Placeholders only.

State invariants:
- Stop reasons are separate flags (opted_out, paused, safety_hold,
  owner_active); ordinary conversation activity never erases a stop.
  Opt-out is permanent absent fresh valid consent (record_consent).
- An ambiguous (possibly delivered) intent is preserved separately from
  unsent approvals, held for intent+thread-matched reconciliation, and
  never re-sent. Reconciliation clears only its own hold reason.
- Resume and dispatch require evidence: verified inbound arrival after
  the idle window, and the exact active claim worker.

Run:  python3 mock_tests.py
"""
import copy

class Thread:
    def __init__(self, tid, authorization="approval", auto_resume=False):
        self.tid = tid
        self.authorization = authorization      # draft | approval | auto
        self.auto_resume = auto_resume
        # Separate stop/activity flags; none erases another.
        self.opted_out = False
        self.paused = False
        self.safety_hold = set()                # set of hold reasons
        self.owner_active = False
        self.agent_sent_ids = set()
        self.handled_inbound = set()
        self.claim = None
        self.pending = None          # unsent approval {intent_id,text,thread,state_version}
        self.unresolved = None       # ambiguous intent, held for reconciliation
        self.intent_counter = 0
        self.state_version = 0
        self.last_owner_at = None
        self.retry_not_before = 0
        self.sent = []

    @property
    def state(self):
        if self.opted_out: return "OPTED_OUT"
        if self.paused: return "PAUSED"
        if self.safety_hold: return "HELD"
        if self.owner_active: return "OWNER_ACTIVE"
        return "AGENT_ACTIVE"

    def snapshot(self):
        return copy.deepcopy(self.__dict__)

    @classmethod
    def restore(cls, snap):
        """Restart recovery: a durable intent recorded before dispatch may
        or may not have reached the transport before a crash. Hold it as
        unresolved for reconciliation; never blind-resend. (Synthetic
        persistence model, not an exactly-once/filesystem guarantee.)"""
        th = cls(snap["tid"]); th.__dict__ = copy.deepcopy(snap)
        if th.pending is not None and th.unresolved is None:
            th.unresolved = th.pending; th.pending = None
            th.safety_hold.add("ambiguous_delivery")
        th.claim = None                         # claims do not survive restart
        return th

    # ---- attribution / stops ----
    def observe_outbound(self, message_id, now, verified_sender=None):
        if message_id is not None and message_id in self.agent_sent_ids:
            return "agent"
        if verified_sender == "owner" and message_id is not None:
            # Owner activity invalidates unsent approvals only. It never
            # clears opt-out/pause/safety-hold, and never discards an
            # unresolved ambiguous intent.
            self.owner_active = True
            self.pending = None
            self.state_version += 1
            self.last_owner_at = now
            return "owner"
        self.safety_hold.add("unknown_attribution")
        self.pending = None
        self.state_version += 1
        return "unknown"

    def pause(self):
        self.paused = True; self.pending = None; self.state_version += 1

    def manual_resume(self):
        """Owner's explicit control clears pause/safety-hold only.
        It never clears opt-out or an unresolved ambiguous intent."""
        if self.opted_out:
            return False
        cleared = self.paused or bool(self.safety_hold)
        self.paused = False
        self.pending = None                     # approvals from during a stop die
        self.state_version += 1
        # Generic resume never clears a permission denial (needs verified
        # restored eligibility) nor an ambiguous hold with unresolved intent.
        self.safety_hold = {r for r in self.safety_hold
                            if r == "permission_denied"
                            or (r == "ambiguous_delivery" and self.unresolved is not None)}
        return bool(cleared)

    def opt_out(self):
        self.opted_out = True; self.pending = None; self.state_version += 1

    def record_consent(self, verified=False):
        """Fresh valid recipient consent, externally verified, is the only
        way back from opt-out. Arbitrary events never imply it."""
        if verified:
            self.opted_out = False
        return not self.opted_out

    def restore_eligibility(self, verified=False):
        """Verified restored connector eligibility is the only recovery
        from a permission denial; generic resume cannot clear it."""
        if verified:
            self.safety_hold.discard("permission_denied")
        return "permission_denied" not in self.safety_hold

    def maybe_resume(self, inbound_id, now, idle_minutes=10, inbound_at=None):
        """Idle auto-resume requires evidence: verified owner-active,
        explicit opt-in, unhandled inbound with verified arrival after
        the idle window ends. Never clears any stop flag."""
        if self.opted_out or self.paused or self.safety_hold:
            return False
        if not self.owner_active or not self.auto_resume:
            return False
        if inbound_id in self.handled_inbound:
            return False
        if inbound_at is None or self.last_owner_at is None:
            return False                        # arrival must be evidenced
        if inbound_at <= self.last_owner_at + idle_minutes * 60:
            return False                        # before idle window ends
        if now < inbound_at:
            return False
        self.owner_active = False
        return True

    # ---- claim ----
    def claim_thread(self, worker):
        if self.claim is not None and self.claim != worker:
            return False
        self.claim = worker; return True

    def release(self, worker):
        if self.claim == worker: self.claim = None

    # ---- propose / dispatch ----
    def propose(self, text):
        self.intent_counter += 1
        self.pending = {"intent_id": f"{self.tid}-intent-{self.intent_counter}",
                        "text": text, "thread": self.tid,
                        "state_version": self.state_version}
        return dict(self.pending)

    def approve_and_send(self, approval, transport, worker=None, now=0):
        """Dispatch gate. Every blocked path makes ZERO transport calls.
        The exact active claim worker is required (omitted != allowed)."""
        if self.opted_out: return "opted_out"
        if self.paused or self.safety_hold or self.owner_active: return "held"
        if self.unresolved is not None: return "held"
        if self.authorization == "draft": return "draft_only"
        if worker is None or self.claim is None or self.claim != worker:
            return "unclaimed"
        if now < self.retry_not_before: return "backoff"
        if (self.pending is None or approval != self.pending
                or approval["state_version"] != self.state_version):
            return "stale_approval"
        # Durable in-flight intent is recorded BEFORE any transport call,
        # so a crash mid-dispatch restarts into hold/reconcile.
        self.unresolved = self.pending
        result = transport.send(self.tid, self.pending["text"],
                                intent_id=self.pending["intent_id"])
        if result["status"] == "ok":
            self.agent_sent_ids.add(result["id"])
            self.sent.append((result["id"], self.pending["text"]))
            self.pending = None; self.unresolved = None
            return "sent"
        if result["status"] == "rate_limited":
            self.retry_not_before = now + result.get("retry_after", 3600)
            self.unresolved = None              # provider refused: not delivered
            return "backoff"
        if result["status"] == "permission_denied":
            self.safety_hold.add("permission_denied"); self.pending = None
            self.unresolved = None              # provider refused: not delivered
            return "denied"
        # Ambiguous: intent already recorded in-flight; preserve, never re-send.
        self.pending = None
        self.safety_hold.add("ambiguous_delivery")
        return "ambiguous"

    def reconcile(self, receipts):
        """Receipts must carry thread + intent identity matching the
        unresolved intent. Cross-thread/incomplete evidence is rejected
        and the hold is retained. Matching clears only the ambiguous
        hold reason, never unrelated stops."""
        if self.unresolved is None:
            return False
        for r in receipts:
            if (r.get("thread") == self.tid
                    and r.get("intent_id") == self.unresolved["intent_id"]
                    and r.get("id")):
                self.agent_sent_ids.add(r["id"])
                self.sent.append((r["id"], self.unresolved["text"]))
                self.unresolved = None
                self.safety_hold.discard("ambiguous_delivery")
                return True
        return False

class Transport:
    def __init__(self, mode="ok", retry_after=3600):
        self.mode = mode; self.calls = 0; self.retry_after = retry_after
    def send(self, tid, text, intent_id=None):
        self.calls += 1
        if self.mode == "ok":
            return {"status": "ok", "id": f"msg-{tid}-{self.calls}", "intent_id": intent_id}
        if self.mode == "rate_limited":
            return {"status": "rate_limited", "retry_after": self.retry_after}
        return {"status": self.mode}

def prune(log, now, keep_days=7):
    return [e for e in log if now - e["ts"] <= keep_days * 86400]

def ready(tid="t1", **kw):
    th = Thread(tid, **kw); th.claim_thread("hook")
    return th, th.propose("hello")

def assert_blocked(th, tr):
    """A fresh claim + approval still makes zero transport calls."""
    th.release(th.claim); th.claim_thread("cron")
    ap = th.propose("again")
    before = tr.calls
    assert th.approve_and_send(ap, tr, "cron", now=99999) in (
        "held", "opted_out", "draft_only")
    assert tr.calls == before

# ---- base scenarios ----
def t_concurrent_claim():
    th = Thread("t1")
    assert th.claim_thread("hook") and not th.claim_thread("cron")
    th.release("hook"); assert th.claim_thread("cron")

def t_takeover_pending_send():
    th, ap = ready()
    assert th.observe_outbound("owner-1", 1000, verified_sender="owner") == "owner"
    assert th.state == "OWNER_ACTIVE" and th.pending is None
    tr = Transport(); assert th.approve_and_send(ap, tr, "hook", 1001) == "held"
    assert tr.calls == 0

def t_resume_requires_evidence():
    th = Thread("t1", auto_resume=True)
    th.observe_outbound("owner-1", 100, verified_sender="owner")
    assert not th.maybe_resume("in-1", 3600)                    # arrival unknown
    assert not th.maybe_resume("in-1", 3600, inbound_at=200)    # before idle end
    assert not th.maybe_resume("in-1", 3600, inbound_at=700)    # == idle end
    th.handled_inbound.add("in-0")
    assert not th.maybe_resume("in-0", 3600, inbound_at=3600)   # handled
    assert th.maybe_resume("in-2", 3600, inbound_at=3600)       # evidenced, newer
    th2 = Thread("t2", auto_resume=False)
    th2.observe_outbound("owner-1", 0, verified_sender="owner")
    assert not th2.maybe_resume("in-9", 99999, inbound_at=99999)

def t_stale_approval_zero_calls():
    th, ap = ready(); th.state_version += 1; tr = Transport()
    assert th.approve_and_send(ap, tr, "hook") == "stale_approval" and tr.calls == 0

def t_rate_limit_backoff_enforced():
    th, ap = ready(); tr = Transport("rate_limited", retry_after=1800)
    assert th.approve_and_send(ap, tr, "hook", now=100) == "backoff"
    assert th.approve_and_send(ap, tr, "hook", now=200) == "backoff"
    assert tr.calls == 1
    assert th.approve_and_send(ap, tr, "hook", now=100 + 1800) == "backoff"
    assert tr.calls == 2

def t_ambiguous_and_matched_reconcile():
    th, ap = ready()
    assert th.approve_and_send(ap, Transport("unknown"), "hook") == "ambiguous"
    assert th.state == "HELD" and th.unresolved is not None and th.pending is None
    assert not th.reconcile([{"thread": "t1", "id": "x", "intent_id": "t1-intent-99"}])
    assert th.unresolved is not None and th.state == "HELD"
    assert th.reconcile([{"thread": "t1", "id": "msg-1", "intent_id": ap["intent_id"]}])
    assert th.unresolved is None and th.state == "AGENT_ACTIVE"

def t_cross_contact_privacy():
    a, b = Thread("a"), Thread("b"); a.agent_sent_ids.add("msg-a")
    assert b.observe_outbound("msg-a", 0) == "unknown"
    assert "msg-a" not in b.agent_sent_ids and b.state == "HELD"

def t_permission_denied_zero_fallback():
    th, ap = ready(); tr = Transport("permission_denied")
    assert th.approve_and_send(ap, tr, "hook") == "denied"
    assert th.state == "HELD" and tr.calls == 1

def t_retention_prune():
    now = 100 * 86400
    assert len(prune([{"ts": now - 8 * 86400}, {"ts": now - 86400}], now)) == 1

def t_held_blocks_dispatch():
    th, ap = ready()
    assert th.observe_outbound(None, 100) == "unknown"
    assert th.state == "HELD" and th.pending is None
    tr = Transport()
    assert th.approve_and_send(ap, tr, "hook", 101) == "held" and tr.calls == 0

def t_unverified_outbound_not_owner():
    th, ap = ready()
    assert th.observe_outbound("some-id", 100) == "unknown" and th.state == "HELD"
    tr = Transport()
    assert th.approve_and_send(ap, tr, "hook", 101) == "held" and tr.calls == 0

def t_draft_authorization_blocks():
    th, ap = ready(authorization="draft"); tr = Transport()
    assert th.approve_and_send(ap, tr, "hook") == "draft_only" and tr.calls == 0

def t_unclaimed_and_omitted_worker_block():
    th = Thread("t1"); ap = th.propose("hello"); tr = Transport()
    assert th.approve_and_send(ap, tr, "hook") == "unclaimed" and tr.calls == 0
    th.claim_thread("cron")
    assert th.approve_and_send(ap, tr) == "unclaimed" and tr.calls == 0  # omitted
    assert th.approve_and_send(ap, tr, "hook") == "unclaimed" and tr.calls == 0
    assert th.approve_and_send(ap, tr, "cron") == "sent" and tr.calls == 1

def t_verified_owner_attribution():
    th, ap = ready()
    assert th.observe_outbound("owner-9", 500, verified_sender="owner") == "owner"
    assert th.state == "OWNER_ACTIVE" and th.last_owner_at == 500

# ---- sequence regressions: stops survive later activity ----
def _stop_then_owner_activity(stop):
    th = Thread("t", auto_resume=True); tr = Transport()
    stop(th)
    th.observe_outbound("owner-1", 100, verified_sender="owner")
    assert not th.maybe_resume("in-1", 3600, inbound_at=3600)
    assert_blocked(th, tr)
    return th

def t_optout_survives_owner_activity():
    th = _stop_then_owner_activity(lambda t: t.opt_out())
    assert th.state == "OPTED_OUT"
    th.pause(); assert not th.manual_resume()          # pause/resume cycle
    assert th.state == "OPTED_OUT"                     # never clears opt-out
    assert not th.record_consent()                     # unverified: no
    th.record_consent(verified=True)                   # fresh consent only
    assert not th.opted_out

def t_pause_survives_owner_activity():
    th = _stop_then_owner_activity(lambda t: t.pause())
    assert th.state == "PAUSED"
    assert th.manual_resume()                          # reason-appropriate
    assert not th.paused

def t_unknown_hold_survives_owner_activity():
    th = _stop_then_owner_activity(lambda t: t.observe_outbound(None, 0))
    assert th.safety_hold == {"unknown_attribution"}

def t_denial_survives_owner_activity():
    def deny(t):
        t.claim_thread("hook"); ap = t.propose("hi")
        assert t.approve_and_send(ap, Transport("permission_denied"), "hook") == "denied"
    th = _stop_then_owner_activity(deny)
    assert th.safety_hold == {"permission_denied"}

def t_ambiguous_survives_owner_activity_and_reconciles():
    th, ap = ready(auto_resume=True); tr = Transport()
    assert th.approve_and_send(ap, Transport("unknown"), "hook") == "ambiguous"
    th.observe_outbound("owner-1", 100, verified_sender="owner")
    assert th.unresolved is not None                   # intent preserved
    assert not th.maybe_resume("in-1", 3600, inbound_at=3600)
    assert_blocked(th, tr)
    # Matching reconciliation clears only the ambiguous hold; the thread
    # is still owner-active, so dispatch stays blocked until resume.
    assert th.reconcile([{"thread": "t1", "id": "msg-1", "intent_id": ap["intent_id"]}])
    assert not th.safety_hold and th.owner_active
    assert th.maybe_resume("in-2", 3600, inbound_at=3600)   # normal resume now

def t_reconcile_never_releases_unrelated_stop():
    th, ap = ready()
    assert th.approve_and_send(ap, Transport("unknown"), "hook") == "ambiguous"
    th.opt_out()
    assert th.reconcile([{"thread": "t1", "id": "msg-1", "intent_id": ap["intent_id"]}])
    assert th.state == "OPTED_OUT"                     # stop untouched
    assert_blocked(th, Transport())

def t_cross_thread_receipt_rejected():
    a, apa = ready("a"); b, apb = ready("b")
    assert a.approve_and_send(apa, Transport("unknown"), "hook") == "ambiguous"
    assert b.approve_and_send(apb, Transport("unknown"), "hook") == "ambiguous"
    assert apa["intent_id"] != apb["intent_id"]        # unique, thread-bound
    assert not a.reconcile([{"thread": "b", "id": "msg-b",
                             "intent_id": apb["intent_id"]}])
    assert a.unresolved is not None and "msg-b" not in a.agent_sent_ids
    assert not a.reconcile([{"id": "msg-x", "intent_id": apa["intent_id"]}])  # incomplete
    assert a.reconcile([{"thread": "a", "id": "msg-a", "intent_id": apa["intent_id"]}])

def t_snapshot_preserves_stops_and_unresolved():
    th, ap = ready(auto_resume=True)
    assert th.approve_and_send(ap, Transport("unknown"), "hook") == "ambiguous"
    th.opt_out()
    th2 = Thread.restore(th.snapshot())                # restart
    assert th2.opted_out and th2.unresolved is not None
    assert th2.safety_hold == {"ambiguous_delivery"}
    th2.observe_outbound("owner-1", 100, verified_sender="owner")
    assert not th2.maybe_resume("in-1", 3600, inbound_at=3600)
    assert_blocked(th2, Transport())
    assert th2.reconcile([{"thread": "t1", "id": "msg-1", "intent_id": ap["intent_id"]}])
    assert th2.state == "OPTED_OUT"

def t_crash_after_success_restores_snapshot():
    th, ap = ready(); tr = Transport()
    res = tr.send("t1", "hello", intent_id=ap["intent_id"])
    th.unresolved = th.pending; th.pending = None      # in-flight at crash
    th.safety_hold.add("ambiguous_delivery")
    th2 = Thread.restore(th.snapshot())
    assert th2.reconcile([{"thread": "t1", "id": res["id"],
                           "intent_id": ap["intent_id"]}])
    assert th2.unresolved is None and tr.calls == 1    # not repeated

def t_crash_before_receipt_save_predispatch_snapshot():
    # Reviewer reproduction: snapshot after propose, transport succeeds,
    # crash before receipt save, restore must hold, never blind-resend.
    th = Thread("x"); th.claim_thread("hook"); ap = th.propose("hello")
    tr = Transport(); snap = th.snapshot()
    tr.send("x", "hello", intent_id=ap["intent_id"])    # possible success
    rec = Thread.restore(snap)
    assert rec.unresolved is not None and rec.pending is None
    rec.claim_thread("hook")
    assert rec.approve_and_send(ap, tr, "hook", 3600) == "held"
    assert tr.calls == 1                                # no second send
    # Missing receipt evidence: hold retained.
    assert not rec.reconcile([])
    assert rec.unresolved is not None
    # Matching receipt reconciles.
    assert rec.reconcile([{"thread": "x", "id": "msg-x-1",
                           "intent_id": ap["intent_id"]}])
    assert rec.unresolved is None

def t_denial_preserved_through_unknown_and_resume():
    th, ap = ready()
    assert th.approve_and_send(ap, Transport("permission_denied"), "hook") == "denied"
    th.observe_outbound(None, 100)                      # unknown afterwards
    assert "permission_denied" in th.safety_hold        # denial not overwritten
    th.manual_resume()
    assert "permission_denied" in th.safety_hold        # generic resume cannot
    assert_blocked(th, Transport())
    assert not th.restore_eligibility()                 # unverified: no
    assert th.restore_eligibility(verified=True)
    th.manual_resume()
    assert not th.safety_hold

def t_approval_prepared_during_stop_invalid():
    th = Thread("t"); th.pause(); th.claim_thread("hook")
    ap = th.propose("while paused"); tr = Transport()
    th.manual_resume()
    assert th.approve_and_send(ap, tr, "hook") == "stale_approval"
    assert tr.calls == 0
    ap2 = th.propose("fresh after recovery")            # new approval required
    assert th.approve_and_send(ap2, tr, "hook") == "sent" and tr.calls == 1

TESTS = [v for k, v in sorted(globals().items()) if k.startswith("t_")]
if __name__ == "__main__":
    for fn in TESTS:
        fn(); print(f"PASS {fn.__name__}")
    print(f"\n{len(TESTS)}/{len(TESTS)} synthetic tests passed")
