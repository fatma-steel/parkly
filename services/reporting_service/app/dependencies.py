from py_common.auth import require_role


operator_user = require_role("ADMIN", "OPERATOR")

