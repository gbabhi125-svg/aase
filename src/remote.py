"""
src/remote.py — distributed agent dispatch for AASE.

AASE's four agents do not have to run on one machine. This module decides,
for each agent call, whether to execute it locally or send it to a remote
node over HTTP, and returns a uniform result either way.

Configuration lives in .env on the console host:

    AASE_REMOTE_NODE=http://192.168.43.117:8100
    AASE_REMOTE_AGENTS=defender,surgeon
    AASE_REMOTE_TIMEOUT=120
    AASE_REMOTE_FALLBACK=1

With no AASE_REMOTE_NODE set, every agent runs locally and the console
reports a single-node deployment. Nothing else in the project changes.

Design commitments:

  * No new dependencies. Uses urllib from the standard library, so neither
    laptop needs anything installed beyond what AASE already requires.

  * Honest degradation. If the remote node is unreachable mid-cycle and
    fallback is enabled, the agent runs locally and the result is marked
    degraded=True with the reason. The console shows this. A distributed
    system that silently becomes a single-node system while still claiming
    to be distributed would be a lie told by omission.

  * Network time is measured separately from model time. The node reports
    how long the agent itself took; the caller measures the round trip.
    The difference is network overhead, and it is reported as such.
"""

import os
import json
import time
import socket
import urllib.request
import urllib.error
from typing import Dict, Any, Optional, Set

REMOTE_URL = (os.getenv("AASE_REMOTE_NODE") or "").strip().rstrip("/")
_agents_raw = (os.getenv("AASE_REMOTE_AGENTS") or "defender,surgeon").strip().lower()
REMOTE_AGENTS: Set[str] = {a.strip() for a in _agents_raw.split(",") if a.strip()}
TIMEOUT = float(os.getenv("AASE_REMOTE_TIMEOUT", "120"))
FALLBACK = os.getenv("AASE_REMOTE_FALLBACK", "1") not in ("0", "false", "False")
LOCAL_ID = os.getenv("AASE_NODE_ID", socket.gethostname())


def _post(url: str, payload: Dict[str, Any], timeout: float) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _get(url: str, timeout: float) -> Dict[str, Any]:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


class RemoteNode:
    """A peer machine hosting some of the agents."""

    def __init__(self, url: str, timeout: float = TIMEOUT):
        self.url = url.rstrip("/")
        self.timeout = timeout
        self.node_id = None
        self.hosts: Set[str] = set()
        self.provider = None
        self.model = None
        self.last_error = None
        self.reachable = False

    def probe(self, timeout: float = 4.0) -> bool:
        """Check the node is up and record what it hosts. Cheap, no model call."""
        try:
            d = _get(self.url + "/health", timeout)
            self.node_id = d.get("node_id")
            self.hosts = set(d.get("hosts") or [])
            self.provider = d.get("provider")
            self.model = d.get("model")
            self.reachable = True
            self.last_error = None
            return True
        except Exception as e:
            self.reachable = False
            self.last_error = "{}: {}".format(type(e).__name__, str(e)[:160])
            return False

    def call(self, agent: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Run one agent on this node. Raises on transport failure."""
        t0 = time.time()
        out = _post("{}/agent/{}".format(self.url, agent), payload, self.timeout)
        round_trip = round((time.time() - t0) * 1000, 1)
        agent_ms = float(out.get("seconds") or 0) * 1000
        out["round_trip_ms"] = round_trip
        out["net_ms"] = round(max(round_trip - agent_ms, 0), 1)
        return out


class AgentDispatcher:
    """
    One call site for every agent, whether it runs here or on a peer.

        d = AgentDispatcher(prosecutor, defender, coroner, surgeon)
        r = d.prosecutor(trace_str, task, failure_type)
        r["text"], r["where"], r["node_id"], r["seconds"], r["net_ms"]
    """

    def __init__(self, prosecutor=None, defender=None, coroner=None, surgeon=None,
                 remote_url: Optional[str] = None,
                 remote_agents: Optional[Set[str]] = None):
        self.local = {"prosecutor": prosecutor, "defender": defender,
                      "coroner": coroner, "surgeon": surgeon}
        url = remote_url if remote_url is not None else REMOTE_URL
        self.node = RemoteNode(url) if url else None
        self.remote_agents = (remote_agents if remote_agents is not None
                              else REMOTE_AGENTS)
        self.local_id = LOCAL_ID
        if self.node:
            self.node.probe()

    # ── introspection, for the console ───────────────────────────────
    @property
    def distributed(self) -> bool:
        return bool(self.node and self.node.reachable and self.remote_agents)

    def topology(self) -> Dict[str, Any]:
        """What the console displays in its header and pipeline."""
        placement = {}
        for a in ("prosecutor", "defender", "coroner", "surgeon"):
            remote = (a in self.remote_agents and self.node
                      and self.node.reachable and a in self.node.hosts)
            placement[a] = {
                "where": "remote" if remote else "local",
                "node_id": (self.node.node_id if remote else self.local_id),
            }
        return {
            "distributed": self.distributed,
            "local_node": self.local_id,
            "remote_url": self.node.url if self.node else None,
            "remote_node": self.node.node_id if self.node else None,
            "remote_reachable": bool(self.node and self.node.reachable),
            "remote_hosts": sorted(self.node.hosts) if self.node else [],
            "remote_provider": self.node.provider if self.node else None,
            "remote_model": self.node.model if self.node else None,
            "remote_error": self.node.last_error if self.node else None,
            "configured_remote": sorted(self.remote_agents),
            "fallback_enabled": FALLBACK,
            "placement": placement,
        }

    def recheck(self) -> bool:
        return self.node.probe() if self.node else False

    # ── internals ────────────────────────────────────────────────────
    def _wants_remote(self, agent: str) -> bool:
        return (agent in self.remote_agents and self.node is not None
                and self.node.reachable and agent in self.node.hosts)

    def _local(self, agent, fn, degraded=None):
        t0 = time.time()
        text = fn()
        return {"agent": agent, "text": text, "where": "local",
                "node_id": self.local_id,
                "seconds": round(time.time() - t0, 2),
                "net_ms": 0.0, "round_trip_ms": None,
                "degraded": bool(degraded), "degraded_reason": degraded}

    def _degraded_reason(self, agent: str) -> Optional[str]:
        """
        The agent was configured to run remotely but cannot. Say why.
        Returns None when local execution was the intended plan.
        """
        if agent not in self.remote_agents:
            return None
        if self.node is None:
            return "no remote node configured"
        if not self.node.reachable:
            return "remote node unreachable \u2014 {}".format(
                self.node.last_error or "no response")
        if agent not in self.node.hosts:
            return ("remote node '{}' does not host this agent (hosts: {})"
                    .format(self.node.node_id, ", ".join(sorted(self.node.hosts)) or "none"))
        return None

    def _dispatch(self, agent: str, payload: Dict[str, Any], local_fn):
        if not self._wants_remote(agent):
            return self._local(agent, local_fn, self._degraded_reason(agent))
        try:
            out = self.node.call(agent, payload)
            out.update({"where": "remote", "degraded": False,
                        "degraded_reason": None})
            out.setdefault("agent", agent)
            return out
        except Exception as e:
            reason = "{}: {}".format(type(e).__name__, str(e)[:140])
            self.node.reachable = False
            self.node.last_error = reason
            if not FALLBACK:
                return {"agent": agent, "text": "__API_ERROR__ remote node "
                        "unreachable: {}".format(reason),
                        "where": "remote", "node_id": self.node.node_id,
                        "seconds": 0.0, "net_ms": 0.0,
                        "degraded": True, "degraded_reason": reason}
            return self._local(
                agent, local_fn,
                degraded="remote node unreachable, ran locally instead \u2014 {}".format(reason))

    # ── the four agents ──────────────────────────────────────────────
    def prosecutor(self, trace: str, task: str = "",
                   failure_type: str = "unknown \u2014 determine from trace"):
        return self._dispatch(
            "prosecutor",
            {"trace": trace, "task": task, "failure_type": failure_type},
            lambda: self.local["prosecutor"].analyze(trace, failure_type, task))

    def defender(self, trace: str, task: str = "",
                 failure_type: str = "unknown \u2014 determine from trace"):
        return self._dispatch(
            "defender",
            {"trace": trace, "task": task, "failure_type": failure_type},
            lambda: self.local["defender"].analyze(trace, failure_type, task))

    def coroner(self, trace: str, prosecutor_arg: str, defender_arg: str,
                failure_type: str = "unknown \u2014 determine from trace",
                ranked: bool = False):
        def _l():
            c = self.local["coroner"]
            fn = (c.decide_ranked if (ranked and hasattr(c, "decide_ranked"))
                  else c.decide)
            return fn(trace, prosecutor_arg, defender_arg, failure_type)
        return self._dispatch(
            "coroner",
            {"trace": trace, "prosecutor": prosecutor_arg,
             "defender": defender_arg, "failure_type": failure_type,
             "ranked": ranked},
            _l)

    def surgeon(self, system_prompt: str, failure_type: str, fix: str):
        """
        Returns the same shape as the others plus before/after/clause.
        The Surgeon does no model call in the default implementation, so
        its remote cost is almost entirely network.
        """
        if not self._wants_remote("surgeon"):
            why = self._degraded_reason("surgeon")
            t0 = time.time()
            after = self.local["surgeon"].apply_fix(system_prompt, failure_type, fix)
            return {"agent": "surgeon", "where": "local", "node_id": self.local_id,
                    "before": system_prompt, "after": after,
                    "clause": after.replace(system_prompt, "").strip(),
                    "delta": len(after) - len(system_prompt),
                    "seconds": round(time.time() - t0, 2),
                    "net_ms": 0.0, "degraded": bool(why), "degraded_reason": why}
        try:
            out = self.node.call("surgeon", {
                "system_prompt": system_prompt,
                "failure_type": failure_type, "fix": fix})
            out.update({"where": "remote", "degraded": False,
                        "degraded_reason": None})
            out.setdefault("agent", "surgeon")
            return out
        except Exception as e:
            reason = "{}: {}".format(type(e).__name__, str(e)[:140])
            self.node.reachable = False
            self.node.last_error = reason
            t0 = time.time()
            after = self.local["surgeon"].apply_fix(system_prompt, failure_type, fix)
            return {"agent": "surgeon", "where": "local", "node_id": self.local_id,
                    "before": system_prompt, "after": after,
                    "clause": after.replace(system_prompt, "").strip(),
                    "delta": len(after) - len(system_prompt),
                    "seconds": round(time.time() - t0, 2), "net_ms": 0.0,
                    "degraded": True,
                    "degraded_reason": "remote node unreachable, ran locally "
                                       "instead \u2014 {}".format(reason)}