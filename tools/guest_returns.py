"""Gate only repeat offers. Recruitment, race rewards and joined dialogue stay intact."""
from copy import deepcopy


def guest_return(n, normal, other=None):
    # G232 says who was selected most recently. It can outlive the guest's
    # membership. Read Support when the player talks, including on a loaded save.
    if not 1 <= n <= 10:
        raise ValueError(f"Check returning guest {n} before adding an offer")
    status = {"cmd": "cmd_showmsg", "key": "message_talk", "name": "",
              "text": "${::Rokugan.guestUnavailable(%d)}" % n, "uiclose": 2}
    return [
        {"cmd": "cmd_script", "desc": "SCRIPT", "code": "W = ::Rokugan.canAskGuest(%d);" % n},
        {"cmd": "cmd_if", "reqs": [{"lvar": "W", "op": "==", "rvar": True}],
         "cmdblocks": [normal, [status] + deepcopy(other or [])]},
    ]
