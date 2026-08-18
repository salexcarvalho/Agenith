# Quickstart: Boards & Tasks

Validates the acceptance scenarios in `spec.md` against a running `001`-`006` foundation stack.
Requires an authenticated session (`cookies.txt`) with membership in a Project.

## 1. Create a board and manage columns (US1)

```bash
PROJECT_ID=<from 003's quickstart>

curl -s -X POST "http://localhost:8000/projects/$PROJECT_ID/boards" \
  -b cookies.txt -d '{"name":"Sprint Board"}'
# -> 201, 5 default columns
BOARD_ID=<id from above>
DONE_COLUMN_ID=<Done column id from response>

curl -s -X DELETE "http://localhost:8000/boards/$BOARD_ID/columns/$DONE_COLUMN_ID" -b cookies.txt
# -> 200 (empty column, deletion succeeds)
```

## 2. Create and edit a task (US2)

```bash
TODO_COLUMN_ID=<To Do column id>

curl -s -X POST "http://localhost:8000/boards/$BOARD_ID/tasks" \
  -b cookies.txt -d "{\"column_id\":\"$TODO_COLUMN_ID\",\"title\":\"Set up CI\",\"priority\":\"HIGH\"}"
# -> 201
TASK_ID=<id from above>

curl -s -X PATCH "http://localhost:8000/tasks/$TASK_ID" \
  -b cookies.txt -d '{"due_date":"2026-08-20","labels":["infra"]}'
# -> 200
```

## 3. Move task, hit WIP limit (US3)

```bash
IN_PROGRESS_ID=<In Progress column id>

curl -s -X PATCH "http://localhost:8000/boards/$BOARD_ID/columns" \
  -b cookies.txt -d "{\"columns\":[{\"id\":\"$IN_PROGRESS_ID\",\"name\":\"In Progress\",\"wip_limit\":1}]}"
# `name` is required on every item (contracts/boards-tasks-api.md) — this is a partial update by
# `id`, but each listed item is still a full record, not a sparse field patch. Omitting `name`
# returns 422.

curl -s -X POST "http://localhost:8000/tasks/$TASK_ID/move" \
  -b cookies.txt -d "{\"column_id\":\"$IN_PROGRESS_ID\",\"position\":\"m\"}"
# -> 200 (1st task, within limit)

# create a second task and attempt to move it into the now-full column:
curl -s -X POST "http://localhost:8000/boards/$BOARD_ID/tasks" \
  -b cookies.txt -d "{\"column_id\":\"$TODO_COLUMN_ID\",\"title\":\"Second task\"}"
TASK2_ID=<id>
curl -s -i -X POST "http://localhost:8000/tasks/$TASK2_ID/move" \
  -b cookies.txt -d "{\"column_id\":\"$IN_PROGRESS_ID\",\"position\":\"n\"}"
# -> 409 {"error":{"code":"wip_limit_exceeded","limit":1}}
```

## 4. Checklist, comments, dependencies (US4)

```bash
curl -s -X POST "http://localhost:8000/tasks/$TASK_ID/checklist" \
  -b cookies.txt -d '{"text":"Write pipeline config"}'
ITEM_ID=<id>
curl -s -X PATCH "http://localhost:8000/tasks/$TASK_ID/checklist/$ITEM_ID" \
  -b cookies.txt -d '{"completed":true}'

curl -s -X POST "http://localhost:8000/tasks/$TASK_ID/comments" \
  -b cookies.txt -d '{"body":"Blocked on infra access"}'

curl -s -X POST "http://localhost:8000/tasks/$TASK_ID/dependencies" \
  -b cookies.txt -d "{\"blocked_task_id\":\"$TASK2_ID\"}"
# -> 201 (TASK_ID blocks TASK2_ID)

curl -s -i -X POST "http://localhost:8000/tasks/$TASK2_ID/dependencies" \
  -b cookies.txt -d "{\"blocked_task_id\":\"$TASK_ID\"}"
# -> 409 {"error":{"code":"dependency_cycle"}}

curl -s -X GET "http://localhost:8000/tasks/$TASK_ID/activity" -b cookies.txt
# -> 200, merged: created, moved, checklist item added/completed, comment, dependency
```

## 5. Idea link (US5)

```bash
IDEA_ID=<from 006's quickstart, same project>

curl -s -X POST "http://localhost:8000/boards/$BOARD_ID/tasks" \
  -b cookies.txt -d "{\"column_id\":\"$TODO_COLUMN_ID\",\"title\":\"Implement dark mode\",\"idea_id\":\"$IDEA_ID\"}"
# -> 201, idea_id set

# attempt cross-project link:
OTHER_PROJECT_IDEA_ID=<idea from a different project>
curl -s -i -X POST "http://localhost:8000/boards/$BOARD_ID/tasks" \
  -b cookies.txt -d "{\"column_id\":\"$TODO_COLUMN_ID\",\"title\":\"Bad link\",\"idea_id\":\"$OTHER_PROJECT_IDEA_ID\"}"
# -> 409 {"error":{"code":"cross_project_idea_link"}}
```

## Cleanup

```bash
rm -f cookies.txt
```
