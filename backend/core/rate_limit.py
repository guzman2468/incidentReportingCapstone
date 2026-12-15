"""@file backend/core/rate_limit.py
@package backend.core.rate_limit
Rate-limit values for API operations and the shared SlowAPI limiter instance.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address


## @var RATE_LIMIT_READ
## Allows 60 read requests per minute for a client address.
RATE_LIMIT_READ = "60/minute"
## @var RATE_LIMIT_SENSITIVE
## Shared five-request-per-minute limit for sensitive operations.
RATE_LIMIT_SENSITIVE = "5/minute"
## @var RATE_LIMIT_LOGIN
## Limits login attempts to reduce credential-guessing attacks.
RATE_LIMIT_LOGIN = RATE_LIMIT_SENSITIVE
## @var RATE_LIMIT_REGISTRATION
## Limits reporter registration attempts from one client address.
RATE_LIMIT_REGISTRATION = RATE_LIMIT_SENSITIVE
## @var RATE_LIMIT_CREDENTIAL_CHANGE
## Limits password-change attempts from one client address.
RATE_LIMIT_CREDENTIAL_CHANGE = RATE_LIMIT_SENSITIVE
## @var RATE_LIMIT_ACCOUNT_PROVISIONING
## Limits administrator account and provider provisioning operations.
RATE_LIMIT_ACCOUNT_PROVISIONING = "20/minute"
## @var RATE_LIMIT_DIAGNOSTIC
## Limits access to the database diagnostic endpoint.
RATE_LIMIT_DIAGNOSTIC = "10/minute"
## @var RATE_LIMIT_INCIDENT_SUBMISSION
## Limits new incident submissions from one client address.
RATE_LIMIT_INCIDENT_SUBMISSION = "10/minute"
## @var RATE_LIMIT_INCIDENT_MUTATION
## Limits incident assignment and status mutation requests.
RATE_LIMIT_INCIDENT_MUTATION = "30/minute"
## @var RATE_LIMIT_NOTE_CREATION
## Limits incident note creation requests.
RATE_LIMIT_NOTE_CREATION = "30/minute"


limiter = Limiter(
    key_func=get_remote_address,
)
