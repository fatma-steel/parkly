from py_common.auth import current_user, require_role


operator_user = require_role("ADMIN", "OPERATOR")

