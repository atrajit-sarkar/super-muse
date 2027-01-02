"""Synthetic tests for the human-chat DM system recipe.

Reference sketch only: an in-memory state machine modelling owner
takeover/resume, per-thread claims, exact approval, reconciliation,
retention/deletion, opt-out, rate limits and permission denial.
No real accounts, credentials or live sends. Placeholders only.

Run:  python3 mock_tests.py
"""
import time

class Thread:
    def __init__(self, tid, authorization="approval", auto_resume=False):
        self.tid = tid
        self.authorization = authorization      # draft | approval | auto
        self.auto_resume = auto_resume
        self.state = "AGENT_ACTIVE"             # AGENT_ACTIVE | OWNER_ACTIVE | HELD | OPTED_OUT
        self.agent_sent_ids = set()             # durable ledger (sketch: in-memory)
        self.handled_inbound = set()
        self.claim = None                       # per-thread atomic claim holder
        self.pending = None                     # {text, thread, state_version}
        self.state_version = 0
        self.last_owner_at = None
        self.sent = []                          # (message_id, text)

    def observe_outbound(self, message_id, now):
        """Classify a newly observed outbound message."""
        if message_id in self.agent_sent_ids:
            return "agent"
        if message_id is None:
            self.state = "HELD"                 # unknown sender: fail closed
            return "unknown"
        # Verified owner send: takeover.
        self.state = "OWNER_ACTIVE"
        self.pending = None                     # cancel queued sends / stale cards
        self.state_version += 1
        self.last_owner_at = now
        return "owner"

    def maybe_resume(self, inbound_id, now, idle_minutes=10):
        if self.state == "OPTED_OUT":
            return False
        if inbound_id in self.handled_inbound:
            return False                        # never answer handled messages
        if self.state == "OWNER_ACTIVE":
            if not self.auto_resume:
                return False
            if now - (self.last_owner_at or 0) < idle_minutes * 60:
                return False
        self.state = "AGENT_ACTIVE"
        return True

    def claim_thread(self, worker):
        if self.claim is not None and self.claim != worker:
            return False
        self.claim = worker
        return True

    def release(self, worker):
        if self.claim == worker:
            self.claim = None

    def propose(self, text):
        self.pending = {"text": text, "thread": self.tid,
                        "state_version": self.state_version}
        return self.pending

    def approve_and_send(self, approval, transport):
        """Approval is tied to exact text + thread + state version."""
        if self.state == "OPTED_OUT":
            return "opted_out"
        if (self.pending is None or approval != self.pending
                or approval["state_version"] != self.state_version):
            return "stale_approval"
        result = transport.send(self.tid, self.pending["text"])
        if result["status"] == "ok":
            self.agent_sent_ids.add(result["id"])
            self.sent.append((result["id"], self.pending["text"]))
            self.pending = None
            return "sent"
        if result["status"] == "rate_limited":
            return "backoff"                    # honor limit, no other route
        if result["status"] == "permission_denied":
            self.state = "HELD"
            return "denied"                     # hard stop, no fallback route
        self.state = "HELD"                     # ambiguous: hold, reconcile
        return "ambiguous"

    def reconcile(self, visible_outbound_ids):
        """After crash/ambiguity: adopt receipts, never blind-retry."""
        for mid in visible_outbound_ids:
            self.agent_sent_ids.add(mid)
        if self.pending and any(True for _ in visible_outbound_ids):
            self.pending = None
        if self.state == "HELD":
            self.state = "AGENT_ACTIVE"

    def opt_out(self):
        self.state = "OPTED_OUT"
        self.pending = None

class Transport:
    def __init__(self, mode="ok"):
        self.mode = mode; self.calls = 0
    def send(self, tid, text):
        self.calls += 1
        if self.mode == "ok":
            return {"status": "ok", "id": f"msg-{self.calls}"}
        return {"status": self.mode}

def prune(log, now, keep_days=7):
    """Retention: drop entries older than keep_days."""
    return [e for e in log if now - e["ts"] <= keep_days * 86400]

# ---- scenarios ----
def t_concurrent_claim():
    th = Thread("t1")
    assert th.claim_thread("hook") and not th.claim_thread("cron")
    th.release("hook"); assert th.claim_thread("cron")

def t_takeover_pending_send():
    th = Thread("t1"); th.propose("hello")
    assert th.observe_outbound("owner-1", now=1000) == "owner"
    assert th.state == "OWNER_ACTIVE" and th.pending is None

def t_resume_rules():
    th = Thread("t1", auto_resume=True)
    th.observe_outbound("owner-1", now=0)
    assert not th.maybe_resume("in-1", now=300)          # idle too short
    th.handled_inbound.add("in-0")
    assert not th.maybe_resume("in-0", now=3600)         # already handled
    assert th.maybe_resume("in-2", now=3600)             # new inbound, idle ok
    th2 = Thread("t2", auto_resume=False)
    th2.observe_outbound("owner-1", now=0)
    assert not th2.maybe_resume("in-9", now=99999)       # opt-in required

def t_stale_approval():
    th = Thread("t1"); ap = th.propose("hi")
    th.state_version += 1                                # state changed
    assert th.approve_and_send(ap, Transport()) == "stale_approval"

def t_rate_limit_backoff():
    th = Thread("t1"); ap = th.propose("hi")
    tr = Transport("rate_limited")
    assert th.approve_and_send(ap, tr) == "backoff" and tr.calls == 1

def t_ambiguous_delivery():
    th = Thread("t1"); ap = th.propose("hi")
    assert th.approve_and_send(ap, Transport("unknown")) == "ambiguous"
    assert th.state == "HELD"
    th.reconcile(["msg-1"]); assert th.pending is None and th.state == "AGENT_ACTIVE"

def t_cross_contact_privacy():
    a, b = Thread("a"), Thread("b")
    a.agent_sent_ids.add("msg-a")
    assert b.observe_outbound("msg-a", now=0) == "owner"  # not in b's ledger
    assert "msg-a" not in b.agent_sent_ids

def t_permission_denied():
    th = Thread("t1"); ap = th.propose("hi")
    tr = Transport("permission_denied")
    assert th.approve_and_send(ap, tr) == "denied" and th.state == "HELD"
    assert tr.calls == 1                                  # no fallback route tried

def t_opt_out_hard_stop():
    th = Thread("t1", auto_resume=True); th.opt_out()
    ap = {"text": "hi", "thread": "t1", "state_version": 0}
    th.pending = ap
    assert th.approve_and_send(ap, Transport()) == "opted_out"
    assert not th.maybe_resume("in-1", now=99999)

def t_crash_after_success():
    th = Thread("t1"); ap = th.propose("hi")
    tr = Transport()
    # send succeeds but process crashes before state save:
    res = tr.send("t1", "hi"); assert res["status"] == "ok"
    th.reconcile([res["id"]])                             # receipt adopted
    assert th.pending is None and res["id"] in th.agent_sent_ids
    assert tr.calls == 1                                  # not repeated

def t_retention_prune():
    now = 100 * 86400
    log = [{"ts": now - 8 * 86400}, {"ts": now - 86400}]
    assert len(prune(log, now)) == 1

TESTS = [v for k, v in sorted(globals().items()) if k.startswith("t_")]
if __name__ == "__main__":
    for fn in TESTS:
        fn(); print(f"PASS {fn.__name__}")
    print(f"\n{len(TESTS)}/{len(TESTS)} synthetic tests passed")
