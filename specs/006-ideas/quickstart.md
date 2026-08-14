# Quickstart: Ideas

Validates the acceptance scenarios in `spec.md` end-to-end against a running `001`-`004` foundation
stack. Requires an authenticated session (`cookies.txt`) with membership in a Project from 003's
quickstart.

## 1. Create and edit an idea (US1)

```bash
PROJECT_ID=<from 003's quickstart>

curl -s -X POST "http://localhost:8000/projects/$PROJECT_ID/ideas" \
  -b cookies.txt -d '{"title":"Add dark mode","description":"Users want it","tags":["ux"]}'
# -> 201 {"state":"DRAFT",...}
IDEA_ID=<id from above>

curl -s -X PATCH "http://localhost:8000/ideas/$IDEA_ID" \
  -b cookies.txt -d '{"description":"Users have requested it repeatedly"}'
# -> 200
```

## 2. Move through the lifecycle (US2)

```bash
curl -s -X POST "http://localhost:8000/ideas/$IDEA_ID/transition" \
  -b cookies.txt -d '{"to_state":"PROPOSED"}'
# -> 200 {"state":"PROPOSED"}

curl -s -i -X POST "http://localhost:8000/ideas/$IDEA_ID/transition" \
  -b cookies.txt -d '{"to_state":"APPROVED"}'
# -> 409 {"error":{"code":"invalid_transition"}}  (skips IN_REVIEW)

curl -s -X POST "http://localhost:8000/ideas/$IDEA_ID/transition" \
  -b cookies.txt -d '{"to_state":"IN_REVIEW"}'
curl -s -X POST "http://localhost:8000/ideas/$IDEA_ID/transition" \
  -b cookies.txt -d '{"to_state":"APPROVED","rationale":"Clear value, low effort"}'
# -> 200 {"state":"APPROVED"}
```

## 3. Comments and activity history (US3)

```bash
curl -s -X POST "http://localhost:8000/ideas/$IDEA_ID/comments" \
  -b cookies.txt -d '{"body":"Should this cover the mobile app too?"}'
COMMENT_ID=<id from above>

curl -s -X GET "http://localhost:8000/ideas/$IDEA_ID/activity" -b cookies.txt
# -> 200, chronological: created, transition(DRAFT->PROPOSED), transition(PROPOSED->IN_REVIEW),
#    transition(IN_REVIEW->APPROVED), comment

curl -s -X DELETE "http://localhost:8000/ideas/$IDEA_ID/comments/$COMMENT_ID" -b cookies.txt
curl -s -X GET "http://localhost:8000/ideas/$IDEA_ID/activity" -b cookies.txt
# -> comment entry still present, marked deleted (not removed from timeline)
```

## 4. Terminal state and concurrency (Edge Cases)

```bash
curl -s -X POST "http://localhost:8000/ideas/$IDEA_ID/transition" \
  -b cookies.txt -d '{"to_state":"ARCHIVED"}'
# -> 200 {"state":"ARCHIVED"}

curl -s -i -X POST "http://localhost:8000/ideas/$IDEA_ID/transition" \
  -b cookies.txt -d '{"to_state":"PLANNED"}'
# -> 409 (terminal state, no further transitions)

# comments still allowed on the archived idea:
curl -s -X POST "http://localhost:8000/ideas/$IDEA_ID/comments" \
  -b cookies.txt -d '{"body":"Archiving for now, revisit next quarter"}'
# -> 201
```

## 5. Tenant isolation (non-enumeration)

```bash
# device-c.txt = a user with no relationship to $PROJECT_ID
curl -s -i -X GET "http://localhost:8000/ideas/$IDEA_ID" -b device-c.txt
# -> 404, not 403
```

## Cleanup

```bash
rm -f cookies.txt device-c.txt
```
