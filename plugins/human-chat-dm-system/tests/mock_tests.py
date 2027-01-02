"""Synthetic tests for the human-chat DM system recipe.

Reference sketch only: an in-memory state machine modelling owner
takeover/resume, per-thread claims, exact approval, reconciliation,
retention/deletion, opt-out, rate-limit backoff and permission denial.
No real accounts, credentials or live sends. Placeholders only.
The crash test restores from a persisted snapshot dict (simulating a
state file), not merely the same object.

Run:  python3 mock_tests.py
"""
import copy

class Thread:
    def __init__(self, tid, authorization="approval", auto_resume=False):
        self.tid = tid
        self.authorization = authorization      # draft | approval | auto
        self.auto_resume = auto_resume
        self.state = "AGENT_ACTIVE"  # AGENT_ACTIVE|OWNER_ACTIVE|HELD|PAUSED|OPTED_OUT
        self.agent_sent_ids = set()
        self.handled_inbound = set()
        self.claim = None
        self.pending = None          # {intent_id,text,thread,state_version}
        self.intent_counter = 0
        self.state_version = 0
        self.last_owner_at = None
        self.last_inbound_at = None
        self.retry_not_before = 0
        self.sent = []

    # ---- persistence sketch ----
    def snapshot(self):
        return copy.deepcopy(self.__dict__)

    @classmethod
    def restore(cls, snap):
        th = cls(snap["tid"])
        th.__dict__ = copy.deepcopy(snap)
        return th

    # ---- attribution / takeover ----
    def observe_outbound(self, message_id, now, verified_sender=None):
        """verified_sender: 'owner' only with verified sender evidence
        from the connector; anything else is unknown and fails closed."""
        if message_id is not None and message_id in self.agent_sent_ids:
            return "agent"
        if verified_sender == "owner" and message_id is not None:
            self.state = "OWNER_ACTIVE"
            self.pending = None                 # invalidate pending approvals
            self.state_version += 1
            self.last_owner_at = now
            return "owner"
        # Unknown/unverified attribution: hold, invalidate approvals.
        self.state = "HELD"
        self.pending = None
        self.state_version += 1
        return "unknown"

    def pause(self):
        self.state = "PAUSED"; self.pending = None; self.state_version += 1

    def manual_resume(self):
        """Only the owner's explicit control clears PAUSED/HELD/denial."""
        if self.state in ("PAUSED", "HELD"):
            self.state = "AGENT_ACTIVE"
            return True
        return False

    def maybe_resume(self, inbound_id, now, idle_minutes=10, inbound_at=None):
        """Idle auto-resume: verified OWNER_ACTIVE only, explicit opt-in,
        genuinely newer inbound. Never clears HELD/PAUSED/OPTED_OUT."""
        if self.state != "OWNER_ACTIVE":
            return False
        if not self.auto_resume:
            return False
        if inbound_id in self.handled_inbound:
            return False
        if inbound_at is not None and self.last_owner_at is not None \
                and inbound_at <= self.last_owner_at:
            return False                        # not genuinely newer
        if now - (self.last_owner_at or 0) < idle_minutes * 60:
            return False
        self.state = "AGENT_ACTIVE"
        return True

    # ---- claim ----
    def claim_thread(self, worker):
        if self.claim is not None and self.claim != worker:
            return False
        self.claim = worker
        return True

    def release(self, worker):
        if self.claim == worker:
            self.claim = None

    # ---- propose / dispatch ----
    def propose(self, text):
        self.intent_counter += 1
        self.pending = {"intent_id": f"intent-{self.intent_counter}",
                        "text": text, "thread": self.tid,
                        "state_version": self.state_version}
        return dict(self.pending)

    def approve_and_send(self, approval, transport, worker=None, now=0):
        """Dispatch gate. Every blocked path makes ZERO transport calls."""
        if self.state == "OPTED_OUT":
            return "opted_out"
        if self.state in ("HELD", "PAUSED", "OWNER_ACTIVE"):
            return "held"
        if self.authorization == "draft":
            return "draft_only"
        if self.claim is None or (worker is not None and self.claim != worker):
            return "unclaimed"
        if now < self.retry_not_before:
            return "backoff"
        if (self.pending is None or approval != self.pending
                or approval["state_version"] != self.state_version):
            return "stale_approval"
        result = transport.send(self.tid, self.pending["text"],
                                intent_id=self.pending["intent_id"])
        if result["status"] == "ok":
            self.agent_sent_ids.add(result["id"])
            self.sent.append((result["id"], self.pending["text"]))
            self.pending = None
            return "sent"
        if result["status"] == "rate_limited":
            self.retry_not_before = now + result.get("retry_after", 3600)
            return "backoff"                    # honor limit, no other route
        if result["status"] == "permission_denied":
            self.state = "HELD"; self.pending = None
            return "denied"                     # hard stop, no fallback
        self.state = "HELD"                     # ambiguous: hold, reconcile
        return "ambiguous"

    def reconcile(self, receipts):
        """receipts: [{id, intent_id}] evidence. Only a receipt matching
        the pending intent clears it; unrelated/missing evidence keeps
        the pending intent and the hold."""
        matched = False
        for r in receipts:
            if self.pending and r.get("intent_id") == self.pending["intent_id"]:
                self.agent_sent_ids.add(r["id"])
                self.sent.append((r["id"], self.pending["text"]))
                self.pending = None
                matched = True
        if matched and self.state == "HELD":
            self.state = "AGENT_ACTIVE"
        return matched

    def opt_out(self):
        self.state = "OPTED_OUT"; self.pending = None; self.state_version += 1

class Transport:
    def __init__(self, mode="ok", retry_after=3600):
        self.mode = mode; self.calls = 0; self.retry_after = retry_after
    def send(self, tid, text, intent_id=None):
        self.calls += 1
        if self.mode == "ok":
            return {"status": "ok", "id": f"msg-{self.calls}", "intent_id": intent_id}
        if self.mode == "rate_limited":
            return {"status": "rate_limited", "retry_after": self.retry_after}
        return {"status": self.mode}

def prune(log, now, keep_days=7):
    return [e for e in log if now - e["ts"] <= keep_days * 86400]

def ready(tid="t1", **kw):
    th = Thread(tid, **kw); th.claim_thread("hook")
    return th, th.propose("hello")

# ---- original scenarios ----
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

def t_resume_rules():
    th = Thread("t1", auto_resume=True)
    th.observe_outbound("owner-1", 0, verified_sender="owner")
    assert not th.maybe_resume("in-1", 300, inbound_at=300)
    th.handled_inbound.add("in-0")
    assert not th.maybe_resume("in-0", 3600, inbound_at=3600)
    assert not th.maybe_resume("in-old", 3600, inbound_at=0)   # not newer
    assert th.maybe_resume("in-2", 3600, inbound_at=3600)
    th2 = Thread("t2", auto_resume=False)
    th2.observe_outbound("owner-1", 0, verified_sender="owner")
    assert not th2.maybe_resume("in-9", 99999, inbound_at=99999)

def t_stale_approval_zero_calls():
    th, ap = ready(); th.state_version += 1
    tr = Transport()
    assert th.approve_and_send(ap, tr, "hook") == "stale_approval"
    assert tr.calls == 0

def t_rate_limit_backoff_enforced():
    th, ap = ready(); tr = Transport("rate_limited", retry_after=1800)
    assert th.approve_and_send(ap, tr, "hook", now=100) == "backoff"
    assert th.approve_and_send(ap, tr, "hook", now=200) == "backoff"
    assert tr.calls == 1                        # second call never dispatched
    assert th.approve_and_send(ap, tr, "hook", now=100 + 1800) == "backoff"
    assert tr.calls == 2                        # allowed again after window

def t_ambiguous_and_matched_reconcile():
    th, ap = ready()
    assert th.approve_and_send(ap, Transport("unknown"), "hook") == "ambiguous"
    assert th.state == "HELD" and th.pending is not None
    assert not th.reconcile([{"id": "unrelated", "intent_id": "intent-99"}])
    assert th.pending is not None and th.state == "HELD"   # preserved
    assert "unrelated" not in th.agent_sent_ids
    assert th.reconcile([{"id": "msg-1", "intent_id": ap["intent_id"]}])
    assert th.pending is None and th.state == "AGENT_ACTIVE"

def t_cross_contact_privacy():
    a, b = Thread("a"), Thread("b"); a.agent_sent_ids.add("msg-a")
    assert b.observe_outbound("msg-a", 0) == "unknown"     # unverified in b
    assert "msg-a" not in b.agent_sent_ids and b.state == "HELD"

def t_permission_denied_zero_fallback():
    th, ap = ready(); tr = Transport("permission_denied")
    assert th.approve_and_send(ap, tr, "hook") == "denied"
    assert th.state == "HELD" and tr.calls == 1
    assert not th.maybe_resume("in-1", 99999, inbound_at=99999)  # no timer clear

def t_opt_out_hard_stop():
    th, ap = ready(auto_resume=True); th.opt_out()
    tr = Transport()
    assert th.approve_and_send(ap, tr, "hook") == "opted_out" and tr.calls == 0
    assert not th.maybe_resume("in-1", 99999, inbound_at=99999)

def t_crash_after_success_restores_snapshot():
    th, ap = ready(); tr = Transport()
    res = tr.send("t1", "hello", intent_id=ap["intent_id"])  # succeeds...
    snap = th.snapshot()                                     # ...crash before save of receipt
    th2 = Thread.restore(snap)                               # restart from state file
    assert th2.pending is not None
    assert th2.reconcile([{"id": res["id"], "intent_id": ap["intent_id"]}])
    assert th2.pending is None and tr.calls == 1             # not repeated

def t_retention_prune():
    now = 100 * 86400
    assert len(prune([{"ts": now - 8 * 86400}, {"ts": now - 86400}], now)) == 1

# ---- regression: zero transport calls in blocked states ----
def t_held_blocks_dispatch():
    th, ap = ready()
    assert th.observe_outbound(None, 100) == "unknown"
    assert th.state == "HELD" and th.pending is None
    tr = Transport()
    assert th.approve_and_send(ap, tr, "hook", 101) == "held" and tr.calls == 0

def t_unverified_outbound_not_owner():
    th, ap = ready()
    assert th.observe_outbound("some-id", 100) == "unknown"  # no verified evidence
    assert th.state == "HELD"
    tr = Transport()
    assert th.approve_and_send(ap, tr, "hook", 101) == "held" and tr.calls == 0

def t_paused_blocks_and_timer_never_clears():
    th, ap = ready(auto_resume=True); th.pause()
    tr = Transport()
    assert th.approve_and_send(ap, tr, "hook") == "held" and tr.calls == 0
    assert not th.maybe_resume("in-1", 99999, inbound_at=99999)
    assert th.manual_resume() and th.state == "AGENT_ACTIVE"

def t_held_never_clears_by_timer():
    th = Thread("t", auto_resume=True)
    th.observe_outbound(None, 0)
    assert not th.maybe_resume("in-1", 3600, inbound_at=3600)
    assert th.state == "HELD"

def t_draft_authorization_blocks():
    th, ap = ready(authorization="draft"); tr = Transport()
    assert th.approve_and_send(ap, tr, "hook") == "draft_only" and tr.calls == 0

def t_unclaimed_blocks():
    th = Thread("t1"); ap = th.propose("hello"); tr = Transport()
    assert th.approve_and_send(ap, tr, "hook") == "unclaimed" and tr.calls == 0
    th.claim_thread("cron")
    assert th.approve_and_send(ap, tr, "hook") == "unclaimed" and tr.calls == 0
    assert th.approve_and_send(ap, tr, "cron") == "sent" and tr.calls == 1

def t_verified_owner_attribution():
    th, ap = ready()
    assert th.observe_outbound("owner-9", 500, verified_sender="owner") == "owner"
    assert th.state == "OWNER_ACTIVE" and th.last_owner_at == 500

TESTS = [v for k, v in sorted(globals().items()) if k.startswith("t_")]
if __name__ == "__main__":
    for fn in TESTS:
        fn(); print(f"PASS {fn.__name__}")
    print(f"\n{len(TESTS)}/{len(TESTS)} synthetic tests passed")
