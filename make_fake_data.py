import csv
import random
from datetime import date, timedelta
from pathlib import Path

from faker import Faker

random.seed(42)      # same "random" numbers every run, so your data never changes by surprise
Faker.seed(42)
fake = Faker("en_IN")

OUT = Path("data/raw")
OUT.mkdir(parents=True, exist_ok=True)   # make the folder if it isn't there


def write_csv(filename, rows):
    with open(OUT / filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {filename}: {len(rows)} rows")


N_PATIENTS, N_PROVIDERS, N_ENCOUNTERS = 1000, 40, 5000
departments = ["Cardiology", "Endocrinology", "General Medicine",
               "Orthopedics", "Pediatrics", "Pulmonology", "Emergency"]
diagnoses = ["Type 2 diabetes", "Hypertension", "Asthma", "Fractured wrist",
             "Seasonal flu", "Migraine", "Anemia", "Pneumonia"]
drugs = ["Metformin", "Amlodipine", "Salbutamol", "Ibuprofen", "Atorvastatin", "Paracetamol"]
lab_tests = {"HbA1c": ("%", 4.0, 10.0), "Hemoglobin": ("g/dL", 8.0, 17.0),
             "Systolic BP": ("mmHg", 95, 180), "Cholesterol": ("mg/dL", 120, 300)}

# 1) doctors
providers = [{"provider_id": f"PR{i:04d}", "provider_name": "Dr. " + fake.name(),
              "department": random.choice(departments)} for i in range(1, N_PROVIDERS + 1)]

# 2) patients
patients = [{"patient_id": f"P{i:05d}", "full_name": fake.name(),
             "gender": random.choice(["M", "F"]),
             "birth_date": fake.date_of_birth(minimum_age=1, maximum_age=90).isoformat(),
             "city": fake.city(),
             "insurance_plan": random.choice(["Basic", "Silver", "Gold", "Platinum"])}
            for i in range(1, N_PATIENTS + 1)]

# 3) hospital visits
encounters = []
for i in range(1, N_ENCOUNTERS + 1):
    admit = date(2024, 1, 1) + timedelta(days=random.randint(0, 700))
    encounters.append({
        "encounter_id": f"E{i:06d}",
        "patient_id": f"P{random.randint(1, N_PATIENTS):05d}",
        "provider_id": f"PR{random.randint(1, N_PROVIDERS):04d}",
        "visit_type": random.choice(["Outpatient", "Inpatient", "Emergency"]),
        "diagnosis": random.choice(diagnoses),
        "admit_date": admit.isoformat(),
        "discharge_date": (admit + timedelta(days=random.randint(0, 7))).isoformat(),
    })

# 4) lab results
labs = []
for i in range(1, 8001):
    enc = random.choice(encounters)
    test = random.choice(list(lab_tests))
    unit, low, high = lab_tests[test]
    labs.append({"lab_id": f"L{i:06d}", "encounter_id": enc["encounter_id"],
                 "patient_id": enc["patient_id"], "test_name": test,
                 "result_value": round(random.uniform(low, high), 1),
                 "unit": unit, "result_date": enc["admit_date"]})

# 5) pharmacy
prescriptions = []
for i in range(1, 6001):
    enc = random.choice(encounters)
    prescriptions.append({"rx_id": f"RX{i:06d}", "encounter_id": enc["encounter_id"],
                          "patient_id": enc["patient_id"], "drug_name": random.choice(drugs),
                          "days_supply": random.choice([7, 14, 30, 60, 90])})

# 6) bills
billing = [{"bill_id": "B" + e["encounter_id"][1:], "encounter_id": e["encounter_id"],
            "patient_id": e["patient_id"], "amount_inr": random.randint(500, 150000),
            "status": random.choice(["Paid", "Paid", "Paid", "Pending", "Denied"])}
           for e in encounters]

# Real data is always messy, so we break a few things ON PURPOSE.
# Part 2 is where we clean them.
for p in random.sample(patients, 20):
    p["city"] = ""                       # missing city
for p in random.sample(patients, 15):
    p["gender"] = p["gender"].lower()    # "m" instead of "M"
patients.extend(random.sample(patients, 10))   # 10 duplicate patients
for lab in random.sample(labs, 40):
    lab["result_value"] = ""             # missing lab value

write_csv("providers.csv", providers)
write_csv("patients.csv", patients)
write_csv("encounters.csv", encounters)
write_csv("lab_results.csv", labs)
write_csv("prescriptions.csv", prescriptions)
write_csv("billing.csv", billing)