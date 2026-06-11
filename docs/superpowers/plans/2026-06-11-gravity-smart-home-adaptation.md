# Gravity Smart Home — Adaptation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Adapt the existing ai-lead-agent MVP for Gravity smart home company by adding domain-specific form fields, classification logic, and updated integrations.

**Architecture:** Extend existing FastAPI + React architecture. Add 3 new fields (object_type, area, interest) to the schema, form, and pipeline. Replace hot/warm/cold classification with Gravity-specific professional/wireless/consultation. Update AI prompt, Telegram format, and Google Sheets structure.

**Tech Stack:** Python 3.12 · FastAPI · Pydantic v2 · React 19 · Vite · LiteLLM · Google Sheets API · Telegram Bot API

---

## File Map

| File | Action | Purpose |
|---|---|---|
| `backend/app/schemas.py` | Modify | Add `object_type`, `area`, `interest` fields to `LeadRequest` |
| `backend/app/domain/classifier.py` | Modify | Add `classify_gravity_lead()` with professional/wireless/consultation logic |
| `backend/app/domain/normalizer.py` | Modify | Add `normalize_area()`, `normalize_interest()` |
| `backend/app/services/lead_processing.py` | Modify | Update AI prompt, wire new fields through pipeline |
| `backend/app/clients/telegram_notifier.py` | Modify | Add object_type, area, interest to message format |
| `backend/app/clients/google_sheets_client.py` | Modify | Expand range from A:U to A:X (24 columns) |
| `src/features/lead-form/constants.js` | Modify | Add new fields to `EMPTY_FORM_DATA` |
| `src/features/lead-form/components/LeadForm.jsx` | Modify | Add Select, NumberInput, MultiSelect components |
| `src/features/lead-form/components/ObjectTypeSelect.jsx` | Create | Dropdown for квартира/будинок/комерція |
| `src/features/lead-form/components/AreaInput.jsx` | Create | Number input for area in m² |
| `src/features/lead-form/components/InterestSelect.jsx` | Create | Multi-select checkboxes for interests |
| `backend/tests/test_classifier.py` | Modify | Add tests for `classify_gravity_lead` |
| `backend/tests/test_normalizer.py` | Modify | Add tests for new normalizers |
| `backend/tests/test_lead_processing.py` | Modify | Update payload fixtures with new fields |
| `examples/lead.payload.json` | Modify | Update example with Gravity fields |

---

## Task 1: Backend Schema — Add Gravity Fields

**Files:**
- Modify: `backend/app/schemas.py:14-36`
- Modify: `examples/lead.payload.json`

- [ ] **Step 1: Add new fields to LeadRequest**

In `backend/app/schemas.py`, add after `line 31` (before `lead_id`):

```python
    object_type: str = Field(
        default="", description="apartment | house | commercial"
    )
    area: float | None = Field(
        default=None, description="Area in square meters"
    )
    interest: list[str] = Field(
        default_factory=list,
        description="smart_home | electrical | energy_independence | wireless",
    )
```

- [ ] **Step 2: Update example payload**

Replace `examples/lead.payload.json` with:

```json
{
  "name": "Олександр",
  "phone": "+38 (067) 123-45-67",
  "email": "oleksandr@example.com",
  "company": "",
  "budget": "",
  "object_type": "apartment",
  "area": 120,
  "interest": ["smart_home", "electrical"],
  "message": "Хочу розумний дім у новобудові, цікавить автоматизація освітлення та клімату.",
  "source": "gravity_website",
  "utm_source": "google",
  "utm_campaign": "smart_home_kyiv",
  "contact_method": "phone",
  "request_purpose": "consultation",
  "session_id": "example-session-id"
}
```

- [ ] **Step 3: Run existing tests to verify no breakage**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/python -m pytest backend/tests/test_leads_api.py -v`
Expected: All existing tests PASS (new fields have defaults)

- [ ] **Step 4: Commit**

```bash
git add backend/app/schemas.py examples/lead.payload.json
git commit -m "feat(schema): add object_type, area, interest fields for Gravity"
```

---

## Task 2: Backend Normalizers — Normalize New Fields

**Files:**
- Modify: `backend/app/domain/normalizer.py`
- Modify: `backend/tests/test_normalizer.py`

- [ ] **Step 1: Write failing tests for new normalizers**

In `backend/tests/test_normalizer.py`, add at the end:

```python
from backend.app.domain.normalizer import normalize_area, normalize_interest


class TestNormalizeArea:
    def test_positive_number(self) -> None:
        assert normalize_area("120") == 120.0

    def test_float(self) -> None:
        assert normalize_area("85.5") == 85.5

    def test_empty_returns_none(self) -> None:
        assert normalize_area("") is None
        assert normalize_area(None) is None  # type: ignore[arg-type]

    def test_non_numeric_returns_none(self) -> None:
        assert normalize_area("abc") is None

    def test_negative_returns_none(self) -> None:
        assert normalize_area("-10") is None

    def test_zero_returns_none(self) -> None:
        assert normalize_area("0") is None


class TestNormalizeInterest:
    def test_valid_values(self) -> None:
        assert normalize_interest(["smart_home", "electrical"]) == [
            "smart_home",
            "electrical",
        ]

    def test_filters_invalid(self) -> None:
        assert normalize_interest(["smart_home", "invalid", "wireless"]) == [
            "smart_home",
            "wireless",
        ]

    def test_empty_list(self) -> None:
        assert normalize_interest([]) == []

    def test_deduplicates(self) -> None:
        assert normalize_interest(["smart_home", "smart_home"]) == ["smart_home"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/python -m pytest backend/tests/test_normalizer.py -v`
Expected: FAIL — `ImportError: cannot import name 'normalize_area'`

- [ ] **Step 3: Implement normalizers**

In `backend/app/domain/normalizer.py`, add at the end of the file:

```python
_VALID_INTERESTS = frozenset(
    {"smart_home", "electrical", "energy_independence", "wireless"}
)


def normalize_area(raw: str | float | None) -> float | None:
    """Parse area string to positive float, or None if invalid."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return float(raw) if raw > 0 else None
    stripped = str(raw).strip()
    if not stripped:
        return None
    try:
        value = float(stripped.replace(",", "."))
    except ValueError:
        return None
    return value if value > 0 else None


def normalize_interest(raw: list[str] | None) -> list[str]:
    """Filter, deduplicate, and sort interest tags."""
    if not raw:
        return []
    seen: set[str] = set()
    result: list[str] = []
    for item in raw:
        tag = item.strip().lower()
        if tag in _VALID_INTERESTS and tag not in seen:
            seen.add(tag)
            result.append(tag)
    return result
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/python -m pytest backend/tests/test_normalizer.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/domain/normalizer.py backend/tests/test_normalizer.py
git commit -m "feat(normalizer): add normalize_area and normalize_interest"
```

---

## Task 3: Backend Classifier — Gravity-Specific Classification

**Files:**
- Modify: `backend/app/domain/classifier.py`
- Modify: `backend/tests/test_classifier.py`

- [ ] **Step 1: Write failing tests for Gravity classifier**

In `backend/tests/test_classifier.py`, add at the end:

```python
from backend.app.domain.classifier import classify_gravity_lead


class TestClassifyGravityLead:
    def test_professional_when_large_area_and_smart_home(self) -> None:
        result = classify_gravity_lead(
            object_type="house",
            area=200.0,
            interest=["smart_home", "electrical"],
            has_contact=True,
            message="Хочу повний розумний дім з автоматизацією",
        )
        assert result.solution_type == "professional"
        assert "Professional" in result.recommended_next_step

    def test_wireless_when_small_area_and_wireless_interest(self) -> None:
        result = classify_gravity_lead(
            object_type="apartment",
            area=60.0,
            interest=["wireless"],
            has_contact=True,
            message="Цікавить wireless рішення",
        )
        assert result.solution_type == "wireless"

    def test_consultation_when_no_interest(self) -> None:
        result = classify_gravity_lead(
            object_type="apartment",
            area=80.0,
            interest=[],
            has_contact=True,
            message="Хочу дізнатися більше",
        )
        assert result.solution_type == "consultation"

    def test_consultation_when_no_area(self) -> None:
        result = classify_gravity_lead(
            object_type="",
            area=None,
            interest=["smart_home"],
            has_contact=True,
            message="Цікавить smart home",
        )
        assert result.solution_type == "consultation"

    def test_consultation_when_no_contact(self) -> None:
        result = classify_gravity_lead(
            object_type="house",
            area=150.0,
            interest=["smart_home"],
            has_contact=False,
            message="Хочу розумний дім",
        )
        assert result.solution_type == "consultation"

    def test_professional_when_commercial_and_large(self) -> None:
        result = classify_gravity_lead(
            object_type="commercial",
            area=300.0,
            interest=["smart_home", "electrical", "energy_independence"],
            has_contact=True,
            message="Потрібна автоматизація офісу",
        )
        assert result.solution_type == "professional"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/python -m pytest backend/tests/test_classifier.py -v`
Expected: FAIL — `ImportError: cannot import name 'classify_gravity_lead'`

- [ ] **Step 3: Implement Gravity classifier**

In `backend/app/domain/classifier.py`, add after the existing `classify_lead` function:

```python
@dataclass
class GravityClassificationResult:
    solution_type: Literal["professional", "wireless", "consultation"]
    classification_reason: str
    recommended_next_step: str


def classify_gravity_lead(
    *,
    object_type: str,
    area: float | None,
    interest: list[str],
    has_contact: bool,
    message: str,
) -> GravityClassificationResult:
    """Gravity-specific classifier: professional / wireless / consultation.

    professional — large area (>=100m²) + smart_home interest + contact
    wireless    — small area (<100m²) + wireless interest + contact
    consultation — everything else or missing data
    """
    if not has_contact:
        return GravityClassificationResult(
            solution_type="consultation",
            classification_reason="Контактні дані не надані.",
            recommended_next_step="Запросити контактні дані у клієнта.",
        )

    if area is None or area <= 0:
        return GravityClassificationResult(
            solution_type="consultation",
            classification_reason="Площа об'єкта не вказана.",
            recommended_next_step="Уточнити площу об'єкта та тип приміщення.",
        )

    is_large = area >= 100
    has_smart_home = "smart_home" in interest
    has_wireless = "wireless" in interest
    is_commercial = object_type == "commercial"

    if is_large and (has_smart_home or is_commercial):
        return GravityClassificationResult(
            solution_type="professional",
            classification_reason=(
                f"Велика площа ({area:.0f} м²), "
                f"{'комерційний об\'єкт' if is_commercial else 'інтерес до smart home'}."
            ),
            recommended_next_step=(
                "Зателефонувати, уточнити стадію ремонту та попросити план об'єкта."
            ),
        )

    if has_wireless and not is_large:
        return GravityClassificationResult(
            solution_type="wireless",
            classification_reason=(
                f"Площа {area:.0f} м², інтерес до wireless рішень."
            ),
            recommended_next_step=(
                "Запропонувати wireless-комплект, уточнити кількість кімнат."
            ),
        )

    return GravityClassificationResult(
        solution_type="consultation",
        classification_reason="Потрібна додаткова консультація для визначення рішення.",
        recommended_next_step="Зателефонувати для консультації та уточнення потреб.",
    )
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/python -m pytest backend/tests/test_classifier.py -v`
Expected: All PASS

- [ ] **Step 5: Commit**

```bash
git add backend/app/domain/classifier.py backend/tests/test_classifier.py
git commit -m "feat(classifier): add Gravity-specific professional/wireless/consultation"
```

---

## Task 4: Backend Service — Wire New Fields + Update AI Prompt

**Files:**
- Modify: `backend/app/services/lead_processing.py`

- [ ] **Step 1: Update AI prompt template**

In `backend/app/services/lead_processing.py`, replace `_AI_PROMPT_TEMPLATE` (lines 38-58) with:

```python
_AI_PROMPT_TEMPLATE = """\
You are a smart home CRM analyst for Gravity company. Analyze the lead below and return a JSON object with exactly these keys:
  summary, client_need, urgency (low|medium|high), solution_type (professional|wireless|consultation),
  classification_reason, recommended_next_step.

Rules:
- Write all text values in Ukrainian language.
- summary: 1 short sentence describing the client's need. Example: "Автоматизація освітлення та клімату у квартирі 120 м²."
- client_need: 3-5 words, the core need.
- solution_type: "professional" if large area (>=100m²) or commercial + smart home interest; "wireless" if small area + wireless interest; "consultation" otherwise.
- recommended_next_step: specific action for Gravity manager.

Lead data:
  Name: {name}
  Phone: {phone}
  Email: {email}
  Object type: {object_type}
  Area (m²): {area}
  Interests: {interests}
  Message: {message}
  Source: {source}

Respond ONLY with a valid JSON object. No markdown, no explanation."""
```

- [ ] **Step 2: Update _normalize to include new fields**

In `backend/app/services/lead_processing.py`, update the `_normalize` method (lines 262-279). Add imports at the top:

```python
from backend.app.domain.normalizer import (
    normalize_area,
    normalize_budget,
    normalize_email,
    normalize_interest,
    normalize_message,
    normalize_name,
    normalize_phone,
    normalize_source,
)
```

Then replace the `_normalize` method body:

```python
    def _normalize(self, payload: LeadRequest) -> dict[str, Any]:
        budget = normalize_budget(payload.budget)
        return {
            "name": normalize_name(payload.name),
            "phone": normalize_phone(payload.phone),
            "email": normalize_email(payload.email),
            "company": normalize_name(payload.company),
            "budget_raw": budget.raw,
            "budget_value": budget.value,
            "budget_currency": budget.currency,
            "message": normalize_message(payload.message),
            "source": normalize_source(payload.source),
            "utm_source": payload.utm_source.strip(),
            "utm_campaign": payload.utm_campaign.strip(),
            "utm_medium": payload.utm_medium.strip(),
            "contact_method": payload.contact_method,
            "request_purpose": payload.request_purpose,
            "object_type": payload.object_type.strip().lower(),
            "area": normalize_area(payload.area),
            "interest": normalize_interest(payload.interest),
        }
```

- [ ] **Step 3: Update AI prompt format call**

In `_classify` method (lines 281-337), update the prompt format call to include new fields:

```python
        prompt = _AI_PROMPT_TEMPLATE.format(
            name=normalized.get("name", ""),
            phone=normalized.get("phone", ""),
            email=normalized.get("email", ""),
            object_type=normalized.get("object_type", ""),
            area=normalized.get("area", ""),
            interests=", ".join(normalized.get("interest", [])),
            message=normalized.get("message", ""),
            source=normalized.get("source", ""),
        )
```

- [ ] **Step 4: Update Sheets row builders**

In `_build_submit_row` (lines 340-370), add the 3 new columns after `utm_medium`:

```python
            normalized.get("utm_medium", ""),
            normalized.get("object_type", ""),
            _cell(normalized.get("area")),
            ", ".join(normalized.get("interest", [])),
            classification.summary,
```

Similarly update `_build_draft_row` (lines 373-403):

```python
            normalized.get("utm_medium", ""),
            normalized.get("object_type", ""),
            _cell(normalized.get("area")),
            ", ".join(normalized.get("interest", [])),
            "",  # ai_summary
```

- [ ] **Step 5: Update Google Sheets range**

In `backend/app/clients/google_sheets_client.py`, update default range on line 18:

```python
        range_name: str = "Leads!A:X",
```

- [ ] **Step 6: Run all backend tests**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/python -m pytest backend/tests/ -v`
Expected: All PASS (existing tests use default empty values for new fields)

- [ ] **Step 7: Commit**

```bash
git add backend/app/services/lead_processing.py backend/app/clients/google_sheets_client.py
git commit -m "feat(pipeline): wire Gravity fields through normalize→AI→Sheets"
```

---

## Task 5: Telegram — Update Message Format

**Files:**
- Modify: `backend/app/clients/telegram_notifier.py`

- [ ] **Step 1: Update _build_message to include Gravity fields**

In `backend/app/clients/telegram_notifier.py`, replace `_build_message` method (lines 26-67):

```python
    def _build_message(self, data: dict) -> str:
        lead_type = data.get("lead_type", "").upper()
        solution_type = data.get("solution_type", "")

        name = _escape(data.get("name", "—"))
        company = _escape(data.get("company", "—"))
        phone = _escape(data.get("phone", "—"))
        email = _escape(data.get("email", "—"))
        summary = _escape(data.get("summary", "—"))
        next_step = _escape(data.get("recommended_next_step", "—"))
        budget = _escape(data.get("budget_raw", ""))

        object_type_raw = data.get("object_type", "")
        object_type_map = {
            "apartment": "Квартира",
            "house": "Будинок",
            "commercial": "Комерція",
        }
        object_type = object_type_map.get(object_type_raw, object_type_raw or "")

        area = data.get("area")
        area_str = f"{area:.0f} м²" if area else ""

        interest = data.get("interest", [])
        interest_map = {
            "smart_home": "Smart Home",
            "electrical": "Електрика",
            "energy_independence": "Енергонезалежність",
            "wireless": "Wireless",
        }
        interest_str = " + ".join(
            interest_map.get(i, i) for i in interest
        ) if interest else ""

        lead_number = data.get("lead_number", 0)
        number_str = f" #{lead_number}" if lead_number else ""
        is_draft = "DRAFT" in lead_type

        # Solution type label
        solution_map = {
            "PROFESSIONAL": "🔥 Professional Smart Home",
            "WIRELESS": "📡 Wireless",
            "CONSULTATION": "💬 Консультація",
        }
        solution_label = solution_map.get(
            solution_type.upper(), solution_type
        ) if solution_type else ""

        base_type = lead_type.replace("DRAFT ", "")
        type_icon = {"HOT": "🔥", "WARM": "🌤", "COLD": "❄️"}.get(base_type, "📋")

        header = (
            f"🔔 <b>Незавершена заявка{number_str}</b>"
            if is_draft
            else f"🆕 <b>Заявка Gravity{number_str}</b>"
        )

        msg = f"{header}\n"
        if solution_label:
            msg += f"\n{solution_label}\n"
        msg += f"\n👤 {name}\n"
        msg += f"📞 {phone}\n"
        if email and email != "—":
            msg += f"✉️ {email}\n"
        if object_type or area_str:
            parts = [p for p in [object_type, area_str] if p]
            msg += f"🏠 {' — '.join(parts)}\n"
        if interest_str:
            msg += f"🎯 {interest_str}\n"
        if company and company != "—":
            msg += f"🏢 {company}\n"
        if budget:
            msg += f"💰 {budget}\n"
        if summary and summary != "—":
            msg += f"\n💬 {summary}\n"
        if next_step and next_step != "—" and not is_draft:
            msg += f"\n✅ {next_step}"
        return msg
```

- [ ] **Step 2: Run backend tests**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/python -m pytest backend/tests/test_clients.py -v`
Expected: All PASS

- [ ] **Step 3: Commit**

```bash
git add backend/app/clients/telegram_notifier.py
git commit -m "feat(telegram): add Gravity fields to notification format"
```

---

## Task 6: Frontend — Add New Form Fields

**Files:**
- Modify: `src/features/lead-form/constants.js`
- Create: `src/features/lead-form/components/ObjectTypeSelect.jsx`
- Create: `src/features/lead-form/components/AreaInput.jsx`
- Create: `src/features/lead-form/components/InterestSelect.jsx`
- Modify: `src/features/lead-form/components/LeadForm.jsx`
- Modify: `src/features/lead-form/hooks/useLeadForm.js`

- [ ] **Step 1: Update EMPTY_FORM_DATA**

In `src/features/lead-form/constants.js`, replace `EMPTY_FORM_DATA`:

```javascript
export const EMPTY_FORM_DATA = {
  name: '',
  phone: '',
  email: '',
  company: '',
  budget: '',
  object_type: '',
  area: '',
  interest: [],
  message: '',
}
```

- [ ] **Step 2: Create ObjectTypeSelect component**

Create `src/features/lead-form/components/ObjectTypeSelect.jsx`:

```jsx
const OPTIONS = [
  { value: 'apartment', label: 'Квартира' },
  { value: 'house', label: 'Будинок' },
  { value: 'commercial', label: 'Комерція' },
]

export const ObjectTypeSelect = ({ value, colors, onChange }) => {
  return (
    <div>
      <select
        name="object_type"
        value={value}
        onChange={onChange}
        className="w-full bg-transparent border-b text-white text-[13px] py-1 focus:outline-none focus:border-white transition-colors font-light appearance-none cursor-pointer"
        style={{ borderColor: colors.inputBorder }}
      >
        <option value="" style={{ backgroundColor: colors.modalBg }}>
          Тип об'єкта
        </option>
        {OPTIONS.map((opt) => (
          <option
            key={opt.value}
            value={opt.value}
            style={{ backgroundColor: colors.modalBg }}
          >
            {opt.label}
          </option>
        ))}
      </select>
    </div>
  )
}
```

- [ ] **Step 3: Create AreaInput component**

Create `src/features/lead-form/components/AreaInput.jsx`:

```jsx
export const AreaInput = ({ value, colors, onChange }) => {
  return (
    <div>
      <input
        type="number"
        name="area"
        value={value}
        onChange={onChange}
        placeholder="Площа, м²"
        min="1"
        step="0.1"
        className="w-full bg-transparent border-b text-white placeholder-gray-400 text-[13px] py-1 focus:outline-none focus:border-white transition-colors font-light"
        style={{ borderColor: colors.inputBorder }}
      />
    </div>
  )
}
```

- [ ] **Step 4: Create InterestSelect component**

Create `src/features/lead-form/components/InterestSelect.jsx`:

```jsx
const OPTIONS = [
  { value: 'smart_home', label: 'Smart Home' },
  { value: 'electrical', label: 'Електрика' },
  { value: 'energy_independence', label: 'Енергонезалежність' },
  { value: 'wireless', label: 'Wireless' },
]

export const InterestSelect = ({ value = [], colors, onChange }) => {
  const toggle = (tag) => {
    const next = value.includes(tag)
      ? value.filter((v) => v !== tag)
      : [...value, tag]
    onChange({ target: { name: 'interest', value: next } })
  }

  return (
    <div className="flex flex-wrap gap-2">
      {OPTIONS.map((opt) => {
        const isActive = value.includes(opt.value)
        return (
          <button
            key={opt.value}
            type="button"
            onClick={() => toggle(opt.value)}
            className={`px-3 py-1.5 rounded-full text-[12px] font-medium transition-colors cursor-pointer border ${
              isActive
                ? 'bg-white text-gray-900 border-white'
                : 'bg-transparent text-gray-300 border-gray-500 hover:border-white'
            }`}
          >
            {opt.label}
          </button>
        )
      })}
    </div>
  )
}
```

- [ ] **Step 5: Update LeadForm to include new fields**

In `src/features/lead-form/components/LeadForm.jsx`, add imports after existing component imports:

```jsx
import { ObjectTypeSelect } from './ObjectTypeSelect'
import { AreaInput } from './AreaInput'
import { InterestSelect } from './InterestSelect'
```

Then add the new fields in the form after the `budget` TextField (after line 148):

```jsx
                <ObjectTypeSelect
                  value={formData.object_type}
                  colors={colors}
                  onChange={handleInputChange}
                />

                <AreaInput
                  value={formData.area}
                  colors={colors}
                  onChange={handleInputChange}
                />

                <div>
                  <label className="block text-white text-[15px] font-medium mb-3">
                    Що цікавить:
                  </label>
                  <InterestSelect
                    value={formData.interest}
                    colors={colors}
                    onChange={handleInputChange}
                  />
                </div>
```

- [ ] **Step 6: Run frontend tests**

Run: `cd /home/user/projects/mvp_for_goal_team && npm test`
Expected: All PASS

- [ ] **Step 7: Commit**

```bash
git add src/features/lead-form/
git commit -m "feat(form): add object_type, area, interest fields for Gravity"
```

---

## Task 7: Integration Test — Full Payload Round-Trip

**Files:**
- Modify: `backend/tests/test_lead_processing.py`

- [ ] **Step 1: Add integration test with Gravity fields**

In `backend/tests/test_lead_processing.py`, add a new test:

```python
@pytest.mark.anyio
async def test_gravity_payload_full_pipeline(lead_service, fake_sheets, fake_telegram):
    """Gravity-specific fields flow through normalize → AI → Sheets → Telegram."""
    from backend.app.schemas import LeadRequest

    payload = LeadRequest(
        name="Олександр",
        phone="+380671234567",
        email="test@example.com",
        object_type="apartment",
        area=120,
        interest=["smart_home", "electrical"],
        message="Хочу розумний дім у новобудові",
        source="gravity_website",
    )

    result = await lead_service.process_lead(payload, lead_id="test-gravity-1")

    assert result.lead_id == "test-gravity-1"
    assert result.status == "submitted"

    # Sheets row contains new columns
    assert len(fake_sheets.appended_rows) == 1
    row = fake_sheets.appended_rows[0]
    assert row[14] == "apartment"  # object_type
    assert row[15] == 120.0  # area
    assert row[16] == "smart_home, electrical"  # interest

    # Telegram message contains Gravity fields
    assert len(fake_telegram.sent_messages) == 1
    msg = fake_telegram.sent_messages[0]
    assert "Квартира" in msg
    assert "120 м²" in msg
    assert "Smart Home" in msg
```

- [ ] **Step 2: Run the test**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/python -m pytest backend/tests/test_lead_processing.py -v -k gravity`
Expected: PASS

- [ ] **Step 3: Run full test suite**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/python -m pytest backend/tests/ -v`
Expected: All PASS

- [ ] **Step 4: Commit**

```bash
git add backend/tests/test_lead_processing.py
git commit -m "test: add Gravity payload integration test"
```

---

## Task 8: Lint + Typecheck

- [ ] **Step 1: Run Python linting**

Run: `cd /home/user/projects/mvp_for_goal_team && backend/.venv/bin/ruff check backend/`
Expected: No errors

- [ ] **Step 2: Run frontend linting**

Run: `cd /home/user/projects/mvp_for_goal_team && npm run lint`
Expected: No errors

- [ ] **Step 3: Fix any issues found**

If linting errors exist, fix them before proceeding.

- [ ] **Step 4: Final commit if fixes needed**

```bash
git add -A
git commit -m "style: fix lint issues in Gravity adaptation"
```
