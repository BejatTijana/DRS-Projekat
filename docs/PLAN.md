# KT1 - Development plan

Deadline: 18.12.2026.

## Tijana Bejat
Branch: feature/authentication

- Project infrastructure
- Login and logout
- JWT authentication
- Redis login attempt tracking
- Temporary account blocking
- Token blacklist
- Authentication frontend
- Tests

## Tijana Blagojevic
Branch: feature/user-management

- User model
- Registration
- User profile
- Profile image
- Trail ratings
- Favorite trails
- Frontend and tests

## Teodora
Branch: feature/administration

- User roles
- Author role requests
- User administration
- Request approval and rejection
- Email notifications
- WebSocket communication
- Frontend and tests

## Jovana
Branch: feature/trail-management

- Trail model
- Trail CRUD operations
- Trail images
- Ownership validation
- Comments
- Frontend and tests

## Schedule

12.12. - Project initialization
13.12. - Backend implementation
14.12. - Backend implementation
15.12. - Remaining functionalities
16.12. - Frontend implementation
17.12. - Testing
18.12. - Integration and final verification
19.12. - Individual preparation for defense
20.12. - Team preparation for defense
## Integration status - 28 December 2026

- All feature branches integrated into integration/final.
- Extended demo activity implemented.
- Demo seed idempotence verified.
- 601 automated backend tests passed.
- Frontend production build passed.
- All seven Docker services running.
- Engine, PostgreSQL and Redis health checks passed.
- Weather worker completed a successful check cycle.
- Initial weather unavailability handled without a crash.

Remaining tasks:

- Complete end-to-end functional testing.
- Verify live crossing notifications.
- Verify simulated severe weather alerts and deduplication.
- Verify the application on all team members' computers.
- Merge integration/final into main after verification.
