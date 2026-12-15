# Learner Portal – Get Published CBP Plan API

## 1. Description

This API returns the **latest CBP plan published for the current financial year** for a learner's designation, based on their **state/center**, **department** and **designation**. The response includes the state/center and department details and the recommended courses in the plan, with the competency reference IDs each course covers.

The API is read-only and called by the Learner Portal. It is built for high traffic, such as National Learning Week, using a three-level lookup: **local in-memory cache → Redis → PostgreSQL**.

---

## 2. API details

| | |
|---|---|
| **Method** | `GET` |
| **Service route** | `/v1/learner/cbp-plan` |
| **Auth** | Handled by the layer in front of the service: a bearer token through Kong, or the session cookie through the UI proxy. See section 2.1. |
| **Request body** | None. All inputs go in the query string. |

### 2.1 URL structure and access paths

The API can be reached through two upstream paths, depending on the caller.

| Caller | Base URL | Full endpoint |
|---|---|---|
| **Kong API Gateway** (backend / direct calls) | `{{host}}/api/ai/cbp` | `{{host}}/api/ai/cbp/v1/learner/cbp-plan` |
| **UI proxy** (frontend / browser) | `{{host}}/apis/proxies/v8/ai/cbp` | `{{host}}/apis/proxies/v8/ai/cbp/v1/learner/cbp-plan` |

The service itself serves routes starting with `/v1/...`. The `/api/ai/cbp` and `/apis/proxies/v8/ai/cbp` prefixes are added by Kong and the UI proxy.

**Headers via Kong API Gateway**

| Header | Required | Value |
|---|---|---|
| `Authorization` | Yes | `bearer {{token}}` |

**Headers via UI proxy**

| Header | Required | Value |
|---|---|---|
| `Cookie` | Yes | `{{cookies}}` (the learner's session cookie) |

The Learner Portal should use the **UI proxy** path; the browser sends the session cookie automatically. Use the **Kong** path for backend or service-to-service calls.

### 2.2 Query parameters

| Parameter | Required | Type | Max length | Description |
|---|---|---|---|---|
| `state_center_id` | **Yes** | string | 255 | State / center ID of the learner |
| `department_id` | No | string | 255 | Department ID of the learner. **Omit it or send it empty** for a state/center-level plan (a plan with no department). |
| `designation` | **Yes** | string | 255 | Designation name of the learner. Upper/lower case and extra spaces don't matter (`"Section  Officer"` = `"section officer"`). The spelling must otherwise match. |

### 2.3 Sample requests

**Via Kong API Gateway: department-level plan**
```bash
curl --location '{{host}}/api/ai/cbp/v1/learner/cbp-plan?state_center_id=<STATE_CENTER_ID>&department_id=<DEPARTMENT_ID>&designation=Office%20Assistant' \
  --header 'Authorization: bearer {{token}}'
```

**Via Kong API Gateway: state/center-level plan (no department)**
```bash
curl --location '{{host}}/api/ai/cbp/v1/learner/cbp-plan?state_center_id=<STATE_CENTER_ID>&designation=Office%20Assistant' \
  --header 'Authorization: bearer {{token}}'
```

**Via UI proxy: department-level plan**
```bash
curl --location '{{host}}/apis/proxies/v8/ai/cbp/v1/learner/cbp-plan?state_center_id=<STATE_CENTER_ID>&department_id=<DEPARTMENT_ID>&designation=Office%20Assistant' \
  --header 'Cookie: {{cookies}}'
```

**Via UI proxy: state/center-level plan (no department)**
```bash
curl --location '{{host}}/apis/proxies/v8/ai/cbp/v1/learner/cbp-plan?state_center_id=<STATE_CENTER_ID>&designation=Office%20Assistant' \
  --header 'Cookie: {{cookies}}'
```

### 2.4 Sample response: `200 OK`

```json
{
  "cbp_plan_id": "6f1d2c3b-9a8e-4b7c-8d6e-5f4a3b2c1d0e",
  "state_center_id": "01358339636721254471",
  "state_center_name": "SIKKIM",
  "department_id": "0140249861182832649532",
  "department_name": "Home Department Sikkim",
  "designation_name": "Office Assistant",
  "cbp_plan_data": [
    {
      "identifier": "do_1146506935984373761419",
      "name": "Functions and Office Procedures of an Assistant Section Officer",
      "competencies": [
        {
          "competencyAreaRefId": "COMAREA-000003",
          "competencyThemeRefId": "COMTHEME-000197",
          "competencySubThemeRefId": "COMSUBTHEME-000253"
        }
      ]
    },
    {
      "identifier": "do_1140017961653534721223",
      "name": "Developing Effective Soft Skills",
      "competencies": [
        {
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeRefId": "COMTHEME-000004",
          "competencySubThemeRefId": "COMSUBTHEME-000011"
        },
        {
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeRefId": "COMTHEME-000004",
          "competencySubThemeRefId": "COMSUBTHEME-000013"
        },
        {
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeRefId": "COMTHEME-000005",
          "competencySubThemeRefId": "COMSUBTHEME-000015"
        },
        {
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeRefId": "COMTHEME-000008",
          "competencySubThemeRefId": "COMSUBTHEME-000025"
        },
        {
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeRefId": "COMTHEME-000006",
          "competencySubThemeRefId": "COMSUBTHEME-000019"
        },
        {
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeRefId": "COMTHEME-000011",
          "competencySubThemeRefId": "COMSUBTHEME-000036"
        },
        {
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeRefId": "COMTHEME-000012",
          "competencySubThemeRefId": "COMSUBTHEME-000039"
        }
      ]
    },
    {
      "identifier": "do_11363716750940569611119",
      "name": "Microsoft Teams",
      "competencies": [
        {
          "competencyAreaRefId": "COMAREA-000003",
          "competencyThemeRefId": "COMTHEME-000195",
          "competencySubThemeRefId": "COMSUBTHEME-000241"
        },
        {
          "competencyAreaRefId": "COMAREA-000003",
          "competencyThemeRefId": "COMTHEME-000197",
          "competencySubThemeRefId": "COMSUBTHEME-000251"
        },
        {
          "competencyAreaRefId": "COMAREA-000003",
          "competencyThemeRefId": "COMTHEME-000203",
          "competencySubThemeRefId": "COMSUBTHEME-000270"
        }
      ]
    }
  ]
}
```

### 2.5 Response fields

| Field | Type | Description |
|---|---|---|
| `cbp_plan_id` | string (UUID) / null | ID of the CBP plan created on iGOT when the MDO published this plan. `null` if iGOT did not return a plan ID. |
| `state_center_id` | string | State / center ID |
| `state_center_name` | string | State / center name |
| `department_id` | string / null | Department ID. `null` for a state/center-level plan. |
| `department_name` | string / null | Department name. `null` for a state/center-level plan. |
| `designation_name` | string | Designation name as saved in the plan |
| `cbp_plan_data` | array | Recommended courses in the plan. May be empty. |
| `cbp_plan_data[].identifier` | string | Course ID |
| `cbp_plan_data[].name` | string / null | Course name |
| `cbp_plan_data[].competencies` | array | Competencies covered by the course. May be empty. |
| `cbp_plan_data[].competencies[].competencyAreaRefId` | string / null | Competency area reference ID (for example `COMAREA-000003`) |
| `cbp_plan_data[].competencies[].competencyThemeRefId` | string / null | Competency theme reference ID (for example `COMTHEME-000197`) |
| `cbp_plan_data[].competencies[].competencySubThemeRefId` | string / null | Competency sub-theme reference ID (for example `COMSUBTHEME-000253`) |

### 2.6 Status codes

| Status | Meaning | Response body |
|---|---|---|
| **200** | Published plan found | See section 2.4 |
| **401** | Bearer token (Kong) or session cookie (UI proxy) missing, invalid or expired. Returned by Kong or the UI proxy, not by the service. | Set by Kong / the UI proxy |
| **404** | No published plan for the given inputs. This is a normal case, not a failure. | `{"detail": "No published CBP plan found"}` |
| **422** | A required parameter is missing, or a value is longer than 255 characters | `{"detail": [{"loc": ["query", "designation"], "msg": "Field required", "type": "missing"}]}` |
| **429** | Rate limit exceeded. Returned by Kong. | Set by Kong |
| **500** | Unexpected server error | `{"detail": "Failed to fetch CBP plan"}` |

---

## 3. Business rules

1. Only **published** plans are returned: both the approval request and the designation item must be `APPROVED`. Drafts, plans under review and rejected plans are never returned.
2. Only plans published for the **current financial year** are returned. The plan year is the one the MDO selects when publishing in the MDO portal, stored as `YYYY-YY` (for example `2026-27`) in `mdo_approval.plan_year`. The current financial year runs **1 April to 31 March (IST)**:
   - 15 Dec 2026 → `2026-27`
   - 15 Feb 2027 → `2026-27`
   - 1 Apr 2027 → `2027-28`

   Plans published for an earlier or later plan year, and plans with no plan year recorded (published before plan year was captured), are not returned.
3. If more than one published plan exists for the same state/center, department and designation, the **latest** one is returned:
   ```
   approval_requests.status      = 'APPROVED'
   approval_request_items.status = 'APPROVED'
   mdo_approval.plan_year        = <current financial year>
   ORDER BY approval_requests.updated_at DESC, approval_request_items.created_at DESC
   LIMIT 1
   ```
4. **Department matching:**
   - `department_id` sent → only plans for that department.
   - `department_id` omitted or empty → only **state/center-level** plans (`department_id IS NULL`).
5. **Designation matching** ignores case and whitespace differences (leading/trailing, repeated, tabs, non-breaking spaces). It is compared with the iGOT designation name, falling back to the designation name saved in the plan.
6. Courses are returned as a flat list. A course that appears more than once in a plan is returned only once.
7. Designation-level competencies are not returned. For each course, only the competency area, theme and sub-theme reference IDs are returned; names, descriptions and other iGOT fields are left out.

---

## 4. Scenarios

| Scenario | Result |
|---|---|
| Published plan exists for the given inputs and the current financial year | **200** with the latest plan |
| Plan published only for a previous financial year (for example `2025-26`) | **404** |
| Plan published for a future financial year (for example `2027-28` while the current year is `2026-27`) | **404** until that year starts on 1 April |
| Plan published before plan year was recorded (no plan year) | **404** |
| Kong path called without a bearer token, or with an invalid / expired one | **401** from Kong |
| UI proxy path called without a valid session cookie | **401** from the UI proxy |
| No published plan exists | **404** |
| Plan exists but is not yet published (draft, under review, rejected) | **404** |
| `department_id` sent, but only a state/center-level plan exists | **404**. There is no fallback to the state/center-level plan. |
| `department_id` omitted, but only department-level plans exist | **404** |
| Designation sent with different case or extra spaces | **200**, the plan is matched |
| Designation spelled differently (for example `"Sec. Officer"`) | **404** |
| `designation` or `state_center_id` contains only spaces | **404** |
| `state_center_id` or `designation` missing | **422** |
| Plan exists but has no courses | **200** with `cbp_plan_data: []` |
| Course has no competencies | **200** with that course's `competencies: []` |
| Redis is down | **200 / 404** as normal. Requests are served from the local cache and the DB. |
| Database is down | **500** for keys not already cached. Cached keys keep working. |

---

## 5. Caching

Plan data is cached at two levels: a **local in-memory cache** on each pod, and **Redis**, shared by all pods. "No plan found" answers are cached the same way.

| Setting | Value |
|---|---|
| Cache duration (local cache and Redis) | **4 hours** |
| Local cache size (per pod) | **20,000 entries** (one entry per state/center + department + designation). When full, the **least recently used** entry is removed to make room. |

Any change to a plan takes **up to 4 hours to reflect** on the Learner Portal. A combination that was never requested before shows the latest data immediately.

### Caching scenarios

| Scenario | What the learner sees |
|---|---|
| First request for a combination | Fetched from the DB, then cached for 4 hours |
| Repeat request within 4 hours | Served from the cache (local cache, otherwise Redis) |
| Request after the cache expires (4 hours) | Fetched again from the DB, then cached for another 4 hours |
| New financial year starts (1 April, IST) | The previous year's plan may still show for **up to 4 hours** after midnight, until the cache expires. After that, only the new year's plan is returned. |
| A new plan is published for a designation | It may show **"no plan found"** or the **older plan** for up to 4 hours |
| A published plan is updated (courses or competencies changed) | The **old plan** may show for up to 4 hours |
| A plan is revoked or deleted | The plan may **still show** for up to 4 hours |
| A designation is renamed | The old name may still return a plan, and the new name may show "no plan found", for up to 4 hours |
| Right after a change, before the cache expires | Different pods may return old or new data until the cache expires everywhere |
| Local cache is full (more than 20,000 entries) | The least recently used entry is removed. Its next request is served from Redis, so there is no impact on the learner. |
| Pod restarts or a new pod is added | The local cache starts empty and fills from Redis. No extra DB load. |
| Redis is down | Served from the local cache, otherwise the DB. Redis is skipped for 5 seconds after an error, then retried. |
| An urgent change must reflect immediately | Not automatic. Needs a manual cache clear: delete the Redis keys and restart the pods. |

No HTTP caching headers are sent (no `ETag`, no `Cache-Control`). All caching happens on the server.

---

## 6. High-level architecture

```mermaid
flowchart LR
    subgraph CLIENT["Client layer"]
        LP["Learner Portal<br/>(browser)"]
        BE["Backend / direct<br/>callers"]
    end

    subgraph EDGE["Edge layer"]
        PROXY["UI proxy<br/>/apis/proxies/v8/ai/cbp<br/>session cookie check"]
        KONG["Kong API Gateway<br/>/api/ai/cbp<br/>bearer token, rate limiting"]
    end

    subgraph K8S["Kubernetes: ai-cbp-mdo-service"]
        SVC["K8s Service<br/>load balancer"]
        subgraph POD["Pod x N (HPA on CPU)"]
            direction TB
            ROUTE["API layer<br/>GET /v1/learner/cbp-plan<br/>param validation"]
            CTRL["Controller<br/>cache-aside lookup,<br/>one load per key"]
            L1[("L1 local cache<br/>in-memory LRU<br/>20,000 entries, 4 h")]
            ROUTE --> CTRL
            CTRL <--> L1
        end
        SVC --> ROUTE
    end

    subgraph DATA["Data layer"]
        REDIS[("L2 Redis<br/>shared by all pods<br/>zlib values, 4 h TTL")]
        PG[("PostgreSQL<br/>approval_requests<br/>approval_request_items<br/>mdo_approval (plan_year)")]
    end

    subgraph WRITE["Plan publishing (existing)"]
        MDO["MDO admin"] --> TOOL["CBP Tool / MDO APIs<br/>create, approve, publish"]
    end

    LP -- "HTTPS + Cookie" --> PROXY --> KONG
    BE -- "HTTPS + Authorization: bearer" --> KONG
    KONG -- "/v1/..." --> SVC
    CTRL -- "on L1 miss" --> REDIS
    CTRL -- "on L1 + L2 miss" --> PG
    TOOL -- "writes APPROVED plans" --> PG
```

### Components

| Component | Responsibility |
|---|---|
| **Learner Portal** | Calls the API through the UI proxy with the learner's state/center, department and designation, and shows the plan |
| **UI proxy** | Browser entry point at `/apis/proxies/v8/ai/cbp`. Checks the learner's session cookie and forwards the request. |
| **Kong API Gateway** | Entry point at `/api/ai/cbp`: routing, TLS, bearer token check for direct calls, rate limiting. Strips the prefix and forwards `/v1/...` to the service. |
| **K8s Service + HPA** | Spreads requests across pods; adds pods when CPU rises (for example, National Learning Week) |
| **API layer** | Validates query parameters and returns the response |
| **Controller** | Cache-aside lookup: L1 → L2 → DB. Allows only one load per key at a time, so a popular key never floods Redis or the DB. |
| **L1 local cache** | In-memory on each pod, 4 hours, 20,000 entries (least recently used removed first). Serves most requests with no network call. |
| **L2 Redis** | Shared by all pods, 4 hours, compressed values. New or restarted pods are served from here, not the DB. If Redis is down, it's skipped. |
| **PostgreSQL** | Source of truth for plans. Queried only when both caches miss: one indexed query for the latest approved plan. |
| **CBP Tool / MDO APIs** | Existing write path where MDO admins create, approve and publish plans. Publishing creates the plan on iGOT and stores its ID and plan year in `mdo_approval`. The Learner API only reads what it writes. |

### Read path at a glance

| Path | When | Typical latency |
|---|---|---|
| L1 hit | Most requests | Under 1 ms |
| L2 Redis hit | First request on a pod for a key, or after an L1 entry is removed | ~1 ms |
| Database | First request for a key in 4 hours | A few ms |

### 6.1 API flow

```mermaid
sequenceDiagram
    autonumber
    actor L as Learner
    participant P as Learner Portal
    participant U as UI Proxy
    participant K as Kong Gateway
    participant A as Learner API (Pod)
    participant C as Local Cache (Pod)
    participant R as Redis
    participant D as PostgreSQL

    L->>P: Opens CBP plan page
    P->>U: GET /apis/proxies/v8/ai/cbp/v1/learner/cbp-plan + Cookie
    alt Session cookie missing or invalid
        U-->>P: 401 Unauthorized
    end
    U->>K: Forward request
    Note over K: Direct callers come straight to Kong at /api/ai/cbp/v1/... with Authorization: bearer token
    alt Rate limit exceeded
        K-->>P: 429 Too Many Requests
    end
    K->>A: Forward as GET /v1/learner/cbp-plan

    A->>A: Validate query parameters
    alt Required parameter missing or too long
        A-->>P: 422 Validation error
    end

    A->>A: Build cache key (state, department, normalized designation)
    A->>C: Lookup key

    alt Local cache hit
        C-->>A: Plan JSON or "not found"
    else Local cache miss
        Note over A,C: Only one request per key goes further, concurrent requests wait for its result
        A->>R: GET key (200 ms timeout)
        alt Redis hit
            R-->>A: Compressed plan or "not found"
            A->>A: Decompress
            A->>C: Store for 4 hours
        else Redis miss / down / timeout
            A->>D: Query latest APPROVED plan for the current financial year (LIMIT 1)
            alt Database error
                D-->>A: Error
                A-->>P: 500 Failed to fetch CBP plan
            else Query OK
                D-->>A: Plan row or no row
                A->>A: Build response JSON
                A->>C: Store for 4 hours (oldest entry removed if over 20,000)
                A-)R: SET compressed value, 4 hours TTL (background)
            end
        end
    end

    alt Plan found
        A-->>P: 200 OK with plan
        P-->>L: Show competencies and courses
    else No published plan
        A-->>P: 404 No published CBP plan found
        P-->>L: Show "No CBP plan available"
    end
```

### 6.2 Key design decisions

| Decision | Why |
|---|---|
| Local cache in front of Redis | Most requests are served from pod memory with no network call |
| Redis shared by all pods | New or restarted pods are served from Redis instead of the DB. The DB sees roughly one query per key every 4 hours, however many pods run. |
| One DB load per key at a time | When a popular key expires, 1,000 concurrent requests cause 1 Redis call and at most 1 DB query, not 1,000 |
| "No plan found" is cached too | Learners without a plan don't hit the DB on every request |
| Response stored as ready-to-send JSON | A cache hit skips both the query and JSON encoding |
| Redis values compressed (zlib) | 12.8 KB → 2.6 KB: 5× less Redis memory and network |
| Redis fails open with a circuit breaker | A Redis outage never fails a request. After an error, Redis is skipped for 5 s, so requests don't each wait for a timeout. |
| Redis writes in the background | After a DB load, the response doesn't wait for Redis |
| Local cache limited to 20,000 entries (least recently used removed first) | Caps memory per pod (about 250 MB in the worst case) |

---

## 7. Required DB indexes

These tables are owned by cbp-tool, so the indexes belong in its migrations:

```sql
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_ar_learner_lookup
  ON approval_requests (state_center_id, department_id)
  WHERE status = 'APPROVED';

CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_ari_approved_by_request
  ON approval_request_items (approval_request_id)
  WHERE status = 'APPROVED';
```

`mdo_approval` is owned by this service. Index for the plan year check:

```sql
CREATE INDEX CONCURRENTLY IF NOT EXISTS ix_mdo_approval_item_plan_year
  ON mdo_approval (approval_request_item_id, plan_year);
```
