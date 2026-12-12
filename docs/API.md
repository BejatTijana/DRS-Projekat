# DRS - KT1 API

Base URL: http://localhost:5000/api

## Authentication - Tijana Bejat

POST /auth/login
POST /auth/logout

## Users - Tijana Blagojevic

POST /auth/register
GET /users/me
PUT /users/me
POST /users/me/image

## Ratings and favorites - Tijana Blagojevic

POST /trails/{id}/ratings
GET /trails/{id}/ratings
POST /trails/{id}/favorite
DELETE /trails/{id}/favorite
GET /users/me/favorites

## Administration - Teodora

POST /role-requests
GET /admin/users
DELETE /admin/users/{id}
GET /admin/role-requests
POST /admin/role-requests/{id}/approve
POST /admin/role-requests/{id}/reject

WebSocket: /ws/admin

## Trails - Jovana

GET /trails
GET /trails/{id}
POST /trails
PUT /trails/{id}
DELETE /trails/{id}
POST /trails/{id}/image

## Comments - Jovana

GET /trails/{id}/comments
POST /trails/{id}/comments

## Common conventions

Roles: hiker, author, admin

Authentication:
Authorization: Bearer <JWT>

JSON field names: snake_case

Database identifiers: integer

HTTP status codes:
200 - OK
201 - Created
400 - Bad Request
401 - Unauthorized
403 - Forbidden
404 - Not Found
409 - Conflict
429 - Too Many Requests
500 - Internal Server Error