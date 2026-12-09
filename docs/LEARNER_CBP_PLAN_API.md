# Learner Portal – Get Published CBP Plan API

## 1. Description

This API returns the **latest published CBP plan** for a learner's designation, based on their **state/center**, **department** and **designation**. The response includes the state/center and department details, the competencies mapped to the designation, and the recommended courses in the plan with each course's competencies.

The API is read-only and called by the Learner Portal. It is built for high traffic, such as National Learning Week, using a three-level lookup: **local in-memory cache → Redis → PostgreSQL**.

---

## 2. API details

| | |
|---|---|
| **Method** | `GET` |
| **Endpoint** | `{{base_url}}/v1/learner/cbp-plan` |
| **Auth** | `x-authenticated-user-token` header: a valid iGOT user token with the `PUBLIC` role |
| **Request body** | None. All inputs go in the query string. |

### 2.1 Query parameters

| Parameter | Required | Type | Max length | Description |
|---|---|---|---|---|
| `state_center_id` | **Yes** | string | 255 | State / center ID of the learner |
| `department_id` | No | string | 255 | Department ID of the learner. **Omit it or send it empty** for a state/center-level plan (a plan with no department). |
| `designation` | **Yes** | string | 255 | Designation name of the learner. Upper/lower case and extra spaces don't matter (`"Section  Officer"` = `"section officer"`). The spelling must otherwise match. |

### 2.2 Sample requests

**Department-level plan**
```bash
curl --location '{{base_url}}/v1/learner/cbp-plan?state_center_id=<STATE_CENTER_ID>&department_id=<DEPARTMENT_ID>&designation=Office%20Assistant' \
  --header 'x-authenticated-user-token: <USER_TOKEN>'
```

**State/center-level plan (no department)**
```bash
curl --location '{{base_url}}/v1/learner/cbp-plan?state_center_id=<STATE_CENTER_ID>&designation=Office%20Assistant' \
  --header 'x-authenticated-user-token: <USER_TOKEN>'
```

### 2.3 Sample response: `200 OK`

```json
{
  "state_center_id": "01358339636721254471",
  "state_center_name": "SIKKIM",
  "department_id": "0140249861182832649532",
  "department_name": "Home Department Sikkim",
  "designation_name": "Office Assistant",
  "competencies": [
    {
      "type": "Behavioral",
      "theme": "Solution Orientation",
      "sub_theme": "Attention to Detail"
    },
    {
      "type": "Behavioral",
      "theme": "Outcome Orientation",
      "sub_theme": "Accountability"
    },
    {
      "type": "Behavioral",
      "theme": "Self-awareness",
      "sub_theme": "Self-learning"
    },
    {
      "type": "Behavioral",
      "theme": "Self-awareness",
      "sub_theme": "Purposefulness"
    },
    {
      "type": "Functional",
      "theme": "Office Management",
      "sub_theme": "File/Dak Management"
    },
    {
      "type": "Functional",
      "theme": "Office Management",
      "sub_theme": "Noting and Drafting of Official Communications"
    },
    {
      "type": "Functional",
      "theme": "Digital Fluency",
      "sub_theme": "Digital Tools (MS office, Excel, PPT) & Platforms"
    },
    {
      "type": "Functional",
      "theme": "Office Management",
      "sub_theme": "E-Office"
    },
    {
      "type": "Domain",
      "theme": "Office Procedures",
      "sub_theme": "Dak and File Handling in a Secure Manner"
    },
    {
      "type": "Domain",
      "theme": "Document Processing",
      "sub_theme": "Accurate Typing and Formatting of Confidential Documents"
    },
    {
      "type": "Domain",
      "theme": "Record Management",
      "sub_theme": "Systematic Filing and Indexing"
    },
    {
      "type": "Domain",
      "theme": "Communication",
      "sub_theme": "Drafting of Routine Official Letters"
    },
    {
      "type": "Domain",
      "theme": "IT Skills",
      "sub_theme": "Proficiency in MS Word and E-mail"
    },
    {
      "type": "Domain",
      "theme": "Confidentiality",
      "sub_theme": "Understanding and Maintaining Information Secrecy"
    },
    {
      "type": "Domain",
      "theme": "Dispatch Management",
      "sub_theme": "Procedures for Internal and External Mail"
    },
    {
      "type": "Domain",
      "theme": "Office Equipment",
      "sub_theme": "Operation of Photocopiers and Scanners"
    }
  ],
  "cbp_plan_data": [
    {
      "identifier": "do_1146506935984373761419",
      "name": "Functions and Office Procedures of an Assistant Section Officer",
      "competencies": [
        {
          "competencyAreaName": "Functional",
          "competencyAreaRefId": "COMAREA-000003",
          "competencyThemeName": "Office Management",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000197",
          "competencySubThemeName": "Office Procedures",
          "competencySubThemeRefId": "COMSUBTHEME-000253",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_3046c32f-1f5e-4d35-9011-430b65e842ee",
          "competencyAreaDescription": "Functional competencies are common among many domains, cutting across MDOs, as well as roles and activities.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_a436fdde-d913-4c40-848b-3eebcdaa9b1c",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_4c00cf70-d2b6-46d8-a97e-b49447b342b0",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723530669839,
            "displayName": "Office Management"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723530821028,
            "displayName": "Office Procedures"
          }
        }
      ]
    },
    {
      "identifier": "do_1140017961653534721223",
      "name": "Developing Effective Soft Skills",
      "competencies": [
        {
          "competencyAreaName": "Behavioural",
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeName": "Communication",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000004",
          "competencySubThemeName": "Active Listening",
          "competencySubThemeRefId": "COMSUBTHEME-000011",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_7d82fe14-a0d0-4d79-8ba3-31ed3e81c475",
          "competencyAreaDescription": "Behavioural competencies describe the key values and strengths that help an official perform effectively in a range of roles.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_03633a7b-61ee-4984-bd49-28c895cb564f",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_70235d21-d837-49fb-a191-780da5e99614",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723462793542,
            "displayName": "Communication"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723462860486,
            "displayName": "Active Listening"
          }
        },
        {
          "competencyAreaName": "Behavioural",
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeName": "Communication",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000004",
          "competencySubThemeName": "Verbal & Non-Verbal Fluency",
          "competencySubThemeRefId": "COMSUBTHEME-000013",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_7d82fe14-a0d0-4d79-8ba3-31ed3e81c475",
          "competencyAreaDescription": "Behavioural competencies describe the key values and strengths that help an official perform effectively in a range of roles.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_03633a7b-61ee-4984-bd49-28c895cb564f",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_266260db-b7eb-45cd-bf6b-dbcf5c13f9ab",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723462793542,
            "displayName": "Communication"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723462860485,
            "displayName": "Verbal & Non-Verbal Fluency"
          }
        },
        {
          "competencyAreaName": "Behavioural",
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeName": "Outcome Orientation",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000005",
          "competencySubThemeName": "Goal Setting",
          "competencySubThemeRefId": "COMSUBTHEME-000015",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_7d82fe14-a0d0-4d79-8ba3-31ed3e81c475",
          "competencyAreaDescription": "Behavioural competencies describe the key values and strengths that help an official perform effectively in a range of roles.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_a3303294-9e59-4e8f-927c-46fecf05b173",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_cda1cf16-abf9-42eb-8b77-13508f4c30c0",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723463368513,
            "displayName": "Outcome Orientation"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723463450358,
            "displayName": "Goal Setting"
          }
        },
        {
          "competencyAreaName": "Behavioural",
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeName": "Operational Excellence",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000008",
          "competencySubThemeName": "Planning & Prioritization",
          "competencySubThemeRefId": "COMSUBTHEME-000025",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_7d82fe14-a0d0-4d79-8ba3-31ed3e81c475",
          "competencyAreaDescription": "Behavioural competencies describe the key values and strengths that help an official perform effectively in a range of roles.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_2fd34925-0505-405d-846e-c6c9ad963978",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_7cbd1518-ecf6-4a3b-b32d-f7e737eecfd2",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723463209133,
            "displayName": "Operational Excellence"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723463316494,
            "displayName": "Planning & Prioritization"
          }
        },
        {
          "competencyAreaName": "Behavioural",
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeName": "Collaboration",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000006",
          "competencySubThemeName": "Relationship Management",
          "competencySubThemeRefId": "COMSUBTHEME-000019",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_7d82fe14-a0d0-4d79-8ba3-31ed3e81c475",
          "competencyAreaDescription": "Behavioural competencies describe the key values and strengths that help an official perform effectively in a range of roles.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_2df15912-88c9-49bf-9c2f-20c4ad8a2e88",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_b7e5d35a-b3fa-4b80-8f22-a00bc8865cf3",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723462440034,
            "displayName": "Collaboration"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723462521813,
            "displayName": "Relationship Management"
          }
        },
        {
          "competencyAreaName": "Behavioural",
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeName": "Collaborative Leadership",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000011",
          "competencySubThemeName": "Conflict Management",
          "competencySubThemeRefId": "COMSUBTHEME-000036",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_7d82fe14-a0d0-4d79-8ba3-31ed3e81c475",
          "competencyAreaDescription": "Behavioural competencies describe the key values and strengths that help an official perform effectively in a range of roles.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_9bf70208-ca61-4292-a470-9adcd148aeb2",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_812fbc3e-611b-409a-b18d-d4845c88787c",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723462561730,
            "displayName": "Collaborative Leadership"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723462617078,
            "displayName": "Conflict Management"
          }
        },
        {
          "competencyAreaName": "Behavioural",
          "competencyAreaRefId": "COMAREA-000001",
          "competencyThemeName": "Team Leadership",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000012",
          "competencySubThemeName": "Inspiring others",
          "competencySubThemeRefId": "COMSUBTHEME-000039",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_7d82fe14-a0d0-4d79-8ba3-31ed3e81c475",
          "competencyAreaDescription": "Behavioural competencies describe the key values and strengths that help an official perform effectively in a range of roles.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_a04bc99e-b10e-4a27-92b9-829405265e71",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_b1cafe96-1070-469b-8384-93102d2272bd",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1725254192583,
            "displayName": "Team Leadership"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723466836595,
            "displayName": "Inspiring others"
          }
        }
      ]
    },
    {
      "identifier": "do_11363716750940569611119",
      "name": "Microsoft Teams",
      "competencies": [
        {
          "competencyAreaName": "Functional",
          "competencyAreaRefId": "COMAREA-000003",
          "competencyThemeName": "Digital Fluency",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000195",
          "competencySubThemeName": "Digital Tools ( MS office, Excel, & PPT) & Platforms",
          "competencySubThemeRefId": "COMSUBTHEME-000241",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_3046c32f-1f5e-4d35-9011-430b65e842ee",
          "competencyAreaDescription": "Functional competencies are common among many domains, cutting across MDOs, as well as roles and activities.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_eced98cf-893f-45d7-836a-314cb105ba48",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_7d731d7e-1ffa-4203-8bc9-865f984ef3d2",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723526902496,
            "displayName": "Digital Fluency"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1764826799731,
            "displayName": "Digital Tools ( MS office, Excel, & PPT) & Platforms"
          }
        },
        {
          "competencyAreaName": "Functional",
          "competencyAreaRefId": "COMAREA-000003",
          "competencyThemeName": "Office Management",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000197",
          "competencySubThemeName": "E-Office",
          "competencySubThemeRefId": "COMSUBTHEME-000251",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_3046c32f-1f5e-4d35-9011-430b65e842ee",
          "competencyAreaDescription": "Functional competencies are common among many domains, cutting across MDOs, as well as roles and activities.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_a436fdde-d913-4c40-848b-3eebcdaa9b1c",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_b9cc215c-b88e-490a-95fb-3b482b1e22b8",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723530669839,
            "displayName": "Office Management"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723530821030,
            "displayName": "E-Office"
          }
        },
        {
          "competencyAreaName": "Functional",
          "competencyAreaRefId": "COMAREA-000003",
          "competencyThemeName": "Information & Communication Management",
          "competencyThemeType": "theme",
          "competencyThemeRefId": "COMTHEME-000203",
          "competencySubThemeName": "Dissemination of Information",
          "competencySubThemeRefId": "COMSUBTHEME-000270",
          "competencyAreaIdentifier": "kcmfinal_fw_competencyarea_3046c32f-1f5e-4d35-9011-430b65e842ee",
          "competencyAreaDescription": "Functional competencies are common among many domains, cutting across MDOs, as well as roles and activities.",
          "competencyThemeIdentifier": "kcmfinal_fw_theme_4745b720-a079-4420-9cc0-8b3b9ff224b2",
          "competencyThemeDescription": "",
          "competencySubThemeIdentifier": "kcmfinal_fw_subtheme_da288dd4-84dc-4b2b-ac01-fcc711e29002",
          "competencySubThemeDescription": "",
          "competencyThemeAdditionalProperties": {
            "timeStamp": 1723529575398,
            "displayName": "Information & Communication Management"
          },
          "competencySubThemeAdditionalProperties": {
            "timeStamp": 1723529658424,
            "displayName": "Dissemination of Information"
          }
        }
      ]
    }
  ]
}
```

### 2.4 Response fields

| Field | Type | Description |
|---|---|---|
| `state_center_id` | string | State / center ID |
| `state_center_name` | string | State / center name |
| `department_id` | string / null | Department ID. `null` for a state/center-level plan. |
| `department_name` | string / null | Department name. `null` for a state/center-level plan. |
| `designation_name` | string | Designation name as saved in the plan |
| `competencies` | array | Competencies mapped to the designation: `type` (Behavioral / Functional / Domain), `theme`, `sub_theme`. May be empty. |
| `cbp_plan_data` | array | Recommended courses in the plan. May be empty. |
| `cbp_plan_data[].identifier` | string | Course ID |
| `cbp_plan_data[].name` | string / null | Course name |
| `cbp_plan_data[].competencies` | array | Competencies covered by the course, in the iGOT competency format. May be empty. |

### 2.5 Status codes

| Status | Meaning | Response body |
|---|---|---|
| **200** | Published plan found | See section 2.3 |
| **401** | Token missing, invalid or expired | `{"detail": "Invalid token."}` / `{"detail": "Token has expired."}` |
| **403** | Token has no `PUBLIC` role | `{"detail": "You do not have the required role to make this request."}` |
| **404** | No published plan for the given inputs. This is a normal case, not a failure. | `{"detail": "No published CBP plan found"}` |
| **422** | A required parameter is missing, or a value is longer than 255 characters | `{"detail": [{"loc": ["query", "designation"], "msg": "Field required", "type": "missing"}]}` |
| **500** | Unexpected server error | `{"detail": "Failed to fetch CBP plan"}` |

---

## 3. Business rules

1. Only **published** plans are returned: both the approval request and the designation item must be `APPROVED`. Drafts, plans under review and rejected plans are never returned.
2. If more than one published plan exists for the same state/center, department and designation, the **latest** one is returned:
   ```
   approval_requests.status      = 'APPROVED'
   approval_request_items.status = 'APPROVED'
   ORDER BY approval_requests.updated_at DESC, approval_request_items.created_at DESC
   LIMIT 1
   ```
3. **Department matching:**
   - `department_id` sent → only plans for that department.
   - `department_id` omitted or empty → only **state/center-level** plans (`department_id IS NULL`).
4. **Designation matching** ignores case and whitespace differences (leading/trailing, repeated, tabs, non-breaking spaces). It is compared with the iGOT designation name, falling back to the designation name saved in the plan.
5. Courses are returned as a flat list. A course that appears more than once in a plan is returned only once.
6. Internal fields are not returned (competency ID, proficiency level, delivery mode and their rationales).

---

## 4. Scenarios

| Scenario | Result |
|---|---|
| Published plan exists for the given inputs | **200** with the latest plan |
| No published plan exists | **404** |
| Plan exists but is not yet published (draft, under review, rejected) | **404** |
| `department_id` sent, but only a state/center-level plan exists | **404**. There is no fallback to the state/center-level plan. |
| `department_id` omitted, but only department-level plans exist | **404** |
| Designation sent with different case or extra spaces | **200**, the plan is matched |
| Designation spelled differently (for example `"Sec. Officer"`) | **404** |
| `designation` or `state_center_id` contains only spaces | **404** |
| `state_center_id` or `designation` missing | **422** |
| Plan exists but has no courses | **200** with `cbp_plan_data: []` |
| Plan exists but has no designation competencies | **200** with `competencies: []` |
| Token missing or expired | **401** |
| Token without the `PUBLIC` role | **403** |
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
    end

    subgraph EDGE["Edge layer"]
        KONG["Kong API Gateway<br/>routing, rate limiting"]
    end

    subgraph K8S["Kubernetes: ai-cbp-mdo-service"]
        SVC["K8s Service<br/>load balancer"]
        subgraph POD["Pod x N (HPA on CPU)"]
            direction TB
            ROUTE["API layer<br/>GET /v1/learner/cbp-plan<br/>param validation"]
            AUTH["Auth<br/>JWT + PUBLIC role"]
            CTRL["Controller<br/>cache-aside lookup,<br/>one load per key"]
            L1[("L1 local cache<br/>in-memory LRU<br/>20,000 entries, 4 h")]
            ROUTE --> AUTH --> CTRL
            CTRL <--> L1
        end
        SVC --> ROUTE
    end

    subgraph DATA["Data layer"]
        REDIS[("L2 Redis<br/>shared by all pods<br/>zlib values, 4 h TTL")]
        PG[("PostgreSQL<br/>approval_requests<br/>approval_request_items")]
    end

    subgraph EXT["External"]
        IDP["iGOT identity<br/>JWT public keys"]
    end

    subgraph WRITE["Plan publishing (existing)"]
        MDO["MDO admin"] --> TOOL["CBP Tool / MDO APIs<br/>create, approve, publish"]
    end

    LP -- "HTTPS + user token" --> KONG --> SVC
    AUTH -. "fetch keys once, cached" .-> IDP
    CTRL -- "on L1 miss" --> REDIS
    CTRL -- "on L1 + L2 miss" --> PG
    TOOL -- "writes APPROVED plans" --> PG
```

### Components

| Component | Responsibility |
|---|---|
| **Learner Portal** | Calls the API with the learner's state/center, department and designation, and shows the plan |
| **Kong API Gateway** | Single entry point: routing, TLS, rate limiting |
| **K8s Service + HPA** | Spreads requests across pods; adds pods when CPU rises (for example, National Learning Week) |
| **API layer** | Validates query parameters and returns the response |
| **Auth** | Verifies the iGOT user token and the `PUBLIC` role. Signing keys are fetched from iGOT once and cached. |
| **Controller** | Cache-aside lookup: L1 → L2 → DB. Allows only one load per key at a time, so a popular key never floods Redis or the DB. |
| **L1 local cache** | In-memory on each pod, 4 hours, 20,000 entries (least recently used removed first). Serves most requests with no network call. |
| **L2 Redis** | Shared by all pods, 4 hours, compressed values. New or restarted pods are served from here, not the DB. If Redis is down, it's skipped. |
| **PostgreSQL** | Source of truth for plans. Queried only when both caches miss: one indexed query for the latest approved plan. |
| **CBP Tool / MDO APIs** | Existing write path where MDO admins create, approve and publish plans. The Learner API only reads what it writes. |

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
    participant K as Kong Gateway
    participant A as Learner API (Pod)
    participant C as Local Cache (Pod)
    participant R as Redis
    participant D as PostgreSQL

    L->>P: Opens CBP plan page
    P->>K: GET /v1/learner/cbp-plan (state_center_id, department_id, designation) + user token
    alt Rate limit exceeded
        K-->>P: 429 Too Many Requests
    end
    K->>A: Forward request

    A->>A: Validate token and PUBLIC role
    alt Token missing / invalid / expired
        A-->>P: 401 Unauthorized
    else No PUBLIC role
        A-->>P: 403 Forbidden
    end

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
            A->>D: Query latest APPROVED plan (LIMIT 1)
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
