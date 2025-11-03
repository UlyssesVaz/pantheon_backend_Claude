# 🚀 Athyra Backend - Quick Start Guide

## What We Just Built

You now have **Phase 1** of the two-phase meal generation system:

### ✅ New Database Models
- `MealConceptDraft` - Stores high-level meal concepts
- `ShoppingList` & `ShoppingListItem` - Smart shopping lists
- `UserContext` - Tracks user behavior for quick start intelligence

### ✅ New Services
- `MealConceptGenerator` - AI-powered concept generation (Phase 1)

### ✅ New API Routes
- `/api/meal-concepts/generate` - Generate meal concepts
- `/api/meal-concepts/` - List concepts (by status)
- `/api/meal-concepts/{id}` - Get single concept
- `/api/meal-concepts/{id}/approve` - Approve concept
- `/api/meal-concepts/{id}/reject` - Reject concept
- `/api/meal-concepts/batch-approve` - Batch approve/reject

---

## 🔧 Setup Instructions

### 1. Install Dependencies

```bash
cd pantheon_backend-main
pip install -r requirements.txt
```

### 2. Set Environment Variables

Create or update `.env` file:

```bash
# Database
DATABASE_URL=postgresql://user:password@localhost:5432/athyra

# Auth0
AUTH0_DOMAIN=your-domain.auth0.com
AUTH0_API_AUDIENCE=https://api.athyra.app

# Anthropic AI (REQUIRED for Phase 1)
ANTHROPIC_API_KEY=sk-ant-your-api-key-here

# App
FRONTEND_URL=http://localhost:5173
APP_NAME=Athyra
```

### 3. Run Database Migrations

```bash
# Generate migration for new models
alembic revision --autogenerate -m "Add meal concepts, shopping, and user context"

# Apply migration
alembic upgrade head
```

### 4. Start the Server

```bash
# Development mode
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or if you have the run script
python -m uvicorn app.main:app --reload
```

### 5. Test the API

Open your browser to: `http://localhost:8000/docs`

You'll see the new endpoints under **meal-concepts** tag.

---

## 🧪 Testing Phase 1

### Step 1: Authenticate
You'll need a valid Auth0 token. Get one from your frontend or use the `/api/auth` endpoints.

### Step 2: Generate Concepts

```bash
curl -X POST "http://localhost:8000/api/meal-concepts/generate" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "vibe": "healthy",
    "num_concepts": 5,
    "prefer_quick_meals": false
  }'
```

**Expected Response:**
```json
[
  {
    "id": "uuid-here",
    "name": "Chicken & Rice Bowl",
    "description": "Simple grilled chicken over seasoned rice with roasted vegetables",
    "meal_yield": "3 meals",
    "protein": "Chicken Breast",
    "carb": "Brown Rice",
    "vegetables": ["Broccoli", "Bell Peppers"],
    "prep_time": 40,
    "cost_per_serving": "$$",
    "calories_per_serving": 450,
    "protein_grams": 35,
    "carb_grams": 45,
    "fat_grams": 12,
    "complexity": "prep",
    "status": "pending",
    "user_id": "auth0|...",
    "created_at": "2025-01-15T10:30:00Z"
  },
  ...
]
```

### Step 3: List Pending Concepts

```bash
curl "http://localhost:8000/api/meal-concepts/?status_filter=pending" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Step 4: Approve a Concept

```bash
curl -X PATCH "http://localhost:8000/api/meal-concepts/{concept_id}/approve" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Step 5: List Approved Concepts

```bash
curl "http://localhost:8000/api/meal-concepts/?status_filter=approved" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

---

## 📋 What's Next?

### Phase 2: Detailed Recipe Generation (Coming Next)

Once Phase 1 is working, we'll build:

1. **RecipeDetailGenerator Service**
   - Converts approved concepts to detailed recipes
   - Generates exact ingredients with quantities
   - Creates shopping lists with smart features

2. **Smart Shopping List Generation**
   - Pantry deduction
   - Dietary substitutions
   - Budget optimization
   - One-off ingredient warnings

3. **API Routes for Phase 2**
   - `/api/recipes/generate-from-concepts`
   - `/api/shopping/generate`
   - `/api/shopping/current`

---

## 🐛 Troubleshooting

### Issue: "ANTHROPIC_API_KEY not set"
**Solution**: Add your Anthropic API key to `.env`:
```bash
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### Issue: "Table does not exist"
**Solution**: Run migrations:
```bash
alembic upgrade head
```

### Issue: "401 Unauthorized"
**Solution**: Make sure you're passing a valid Auth0 token in the Authorization header.

### Issue: Claude returns empty array
**Solution**: Check the console logs. The prompt might need adjustment for your use case.

---

## 🎯 Testing Checklist

- [ ] Server starts without errors
- [ ] Can access `/docs` endpoint
- [ ] Can generate meal concepts
- [ ] Concepts stored in database
- [ ] Can list pending concepts
- [ ] Can approve concepts
- [ ] Can reject concepts
- [ ] Can delete concepts

---

## 📊 Database Schema

```sql
-- New tables created:

CREATE TABLE meal_concept_drafts (
    id VARCHAR PRIMARY KEY,
    user_id VARCHAR REFERENCES users(id),
    name VARCHAR NOT NULL,
    description VARCHAR NOT NULL,
    meal_yield VARCHAR NOT NULL,
    protein VARCHAR NOT NULL,
    carb VARCHAR,
    vegetables VARCHAR[],
    prep_time INTEGER NOT NULL,
    cost_per_serving VARCHAR NOT NULL,
    calories_per_serving INTEGER NOT NULL,
    protein_grams INTEGER NOT NULL,
    carb_grams INTEGER NOT NULL,
    fat_grams INTEGER NOT NULL,
    complexity VARCHAR NOT NULL,
    status VARCHAR DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT NOW(),
    recipe_id VARCHAR REFERENCES recipes(id)
);

CREATE TABLE shopping_lists (
    id VARCHAR PRIMARY KEY,
    user_id VARCHAR REFERENCES users(id),
    week_plan_id VARCHAR REFERENCES week_plans(id),
    created_at TIMESTAMP DEFAULT NOW(),
    status VARCHAR DEFAULT 'active',
    price_cap FLOAT,
    reduce_by_pantry BOOLEAN DEFAULT TRUE,
    substitution_preferences JSON
);

CREATE TABLE shopping_list_items (
    id VARCHAR PRIMARY KEY,
    shopping_list_id VARCHAR REFERENCES shopping_lists(id),
    name VARCHAR NOT NULL,
    quantity FLOAT NOT NULL,
    unit VARCHAR NOT NULL,
    purchased BOOLEAN DEFAULT FALSE,
    category VARCHAR,
    estimated_price FLOAT,
    from_recipes VARCHAR[],
    is_pantry_staple BOOLEAN DEFAULT FALSE,
    substituted_from VARCHAR,
    substitution_reason VARCHAR,
    pantry_deduction FLOAT
);

CREATE TABLE user_contexts (
    id VARCHAR PRIMARY KEY,
    user_id VARCHAR REFERENCES users(id) UNIQUE,
    last_plan_created TIMESTAMP,
    last_shop_completed TIMESTAMP,
    last_cook_day TIMESTAMP,
    next_planned_cook_day TIMESTAMP,
    typical_plan_day VARCHAR,
    typical_shop_day VARCHAR,
    typical_cook_days VARCHAR[],
    current_week_plan_id VARCHAR REFERENCES week_plans(id),
    current_shopping_list_id VARCHAR REFERENCES shopping_lists(id),
    updated_at TIMESTAMP DEFAULT NOW()
);
```

---

## 🎉 Success!

If you can successfully:
1. Start the server
2. Generate meal concepts
3. See them in the database
4. Approve/reject them

**You're ready for Phase 2!** 🚀

Next, we'll build the detailed recipe generation and smart shopping list features.

---

## 📞 Need Help?

If you encounter issues:
1. Check the console logs
2. Verify your `.env` file
3. Make sure migrations ran successfully
4. Test with `/docs` interactive API

The party has started! 🎊
