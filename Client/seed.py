from .models import InsurancePlan  # Import your model

def create_insurance_plans():
    plans_data = [
        {
            "name": "Basic Health Care",
            "description": "Essential health coverage for individuals",
            "badge": "Popular",
            "featured": False,
            "price": 1200.00,
            "period": "monthly",
            "maximum_coverage": 250000.00,
            "benefits": [
                "Outpatient consultations",
                "Basic laboratory tests",
                "Generic medications",
                "Annual physical exam"
            ],
            "extra_benefit_count": 0
        },
        {
            "name": "Premium Health Plus",
            "description": "Comprehensive health coverage with hospitalization",
            "badge": "Best Value",
            "featured": True,
            "price": 2500.00,
            "period": "monthly",
            "maximum_coverage": 500000.00,
            "benefits": [
                "All basic plan benefits",
                "Hospitalization coverage",
                "Emergency services",
                "Specialist consultations"
            ],
            "extra_benefit_count": 2
        },
        {
            "name": "Family Care Package",
            "description": "Comprehensive coverage for the whole family",
            "badge": "Family",
            "featured": False,
            "price": 4500.00,
            "period": "monthly",
            "maximum_coverage": 1000000.00,
            "benefits": [
                "All Premium plan benefits",
                "Coverage for spouse and children",
                "Maternity Care",
                "Pediatric Care"
            ],
            "extra_benefit_count": 2
        }
    ]

    for plan in plans_data:
        InsurancePlan.objects.update_or_create(
            name=plan["name"],
            defaults=plan
        )

    print("Insurance plans have been created/updated successfully.")
