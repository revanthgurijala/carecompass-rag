from pathlib import Path

OUT = Path("data/docs")
OUT.mkdir(parents=True, exist_ok=True)

NOTE = "FICTIONAL document for a learning project. Not real medical or hospital policy.\n\n"

docs = {
    "POL-001_hand_hygiene_policy.txt": """CareCompass Hospital - Hand Hygiene Policy (POL-001)
Purpose: reduce infections by keeping hands clean.
Staff must clean their hands at five moments: before touching a patient, before a clean or sterile procedure, after any risk of contact with body fluids, after touching a patient, and after touching things in the patient's surroundings.
Use alcohol-based hand rub when hands are not visibly dirty. Rub for about 20 to 30 seconds.
Use soap and water when hands are visibly dirty. Wash for about 40 to 60 seconds.
Infection Control audits hand hygiene every month. The hospital target is 90 percent compliance.""",

    "POL-002_patient_discharge_policy.txt": """CareCompass Hospital - Patient Discharge Policy (POL-002)
Purpose: make sure every patient leaves safely and knows what to do next.
Before discharge the doctor writes a discharge summary. The nurse reviews every medicine with the patient and family.
Patients with long-term conditions such as diabetes or hypertension get a follow-up appointment within 7 days.
Written instructions are given in the patient's preferred language. Billing must be cleared or an approved payment plan recorded.
The hospital aims to complete discharges before 12 noon.""",

    "SOP-010_medication_reconciliation.txt": """CareCompass Hospital - Medication Reconciliation SOP (SOP-010)
Purpose: avoid mistakes caused by missing or duplicate medicines.
At admission the nurse lists every medicine the patient takes: name, dose and how often. Sources are the patient, family and earlier records.
The pharmacist compares this list with the new doctor orders and flags any difference to the doctor within 24 hours.
The same check is repeated when the patient moves wards and again at discharge.""",

    "EDU-020_type2_diabetes_patient_guide.txt": """CareCompass Hospital - Type 2 Diabetes Patient Guide (EDU-020)
Type 2 diabetes means the body cannot use sugar well, so sugar stays high in the blood.
Daily habits that help: eat regular balanced meals, stay active, take medicines exactly as prescribed, check blood sugar if your doctor asks you to, and look at your feet every day for cuts or sores.
An HbA1c blood test shows average blood sugar over the past few months and is usually repeated every 3 to 6 months.
Get medical help quickly if you feel extremely thirsty, very weak, confused, or notice blurry vision.
This is general information, not personal medical advice.""",

    "ADM-030_appointment_cancellation_policy.txt": """CareCompass Hospital - Appointment Cancellation Policy (ADM-030)
Please cancel or change an appointment at least 24 hours before it.
If a patient misses two appointments in a row, the front desk must reschedule the next one in person or by phone.
Emergency visits are never affected by this policy.
Refunds for cancelled prepaid appointments are processed within 7 working days.""",
}

for name, text in docs.items():
    (OUT / name).write_text(NOTE + text, encoding="utf-8")
    print("wrote", name)
