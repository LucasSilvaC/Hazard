ASSESSMENT_LABELS = (
    "Aircraft",
    "Airport",
    "Airspace Structure",
    "ATC Equipment / Nav Facility / Buildings",
    "Chart Or Publication",
    "Company Policy",
    "Environment - Non Weather Related",
    "Equipment / Tooling",
    "Human Factors",
    "Incorrect / Not Installed / Unavailable Part",
    "Logbook Entry",
    "Manuals",
    "MEL",
    "Procedure",
    "Software and Automation",
    "Staffing",
    "Weather",
)

HUMAN_FACTORS = (
    "Communication Breakdown",
    "Confusion",
    "Distraction",
    "Fatigue",
    "Human-Machine Interface",
    "Physiological - Other",
    "Situational Awareness",
    "Time Pressure",
    "Training / Qualification",
    "Troubleshooting",
    "Workload",
    "Other / Unknown",
)

REPORTER_FUNCTIONS = (
    "Captain", "Check Pilot", "First Officer", "Flight Engineer / Second Officer",
    "Instructor", "Person Manipulating Controls (UAS)", "Pilot Flying",
    "Pilot Not Flying", "Relief Pilot", "Remote PIC (UAS)", "Single Pilot", "Trainee",
    "Visual Observer (UAS)", "Approach", "Coordinator", "Departure", "Enroute",
    "Flight Data / Clearance Delivery", "Flight Service", "Ground", "Handoff / Assist",
    "Local", "Oceanic", "Supervisor / CIC", "Traffic Management", "Inspector",
    "Lead Technician", "Parts / Stores Personnel", "Quality Assurance / Audit",
    "Technician", "Flight Attendant In Charge", "Flight Attendant (On Duty)", "Off Duty",
    "Dispatcher", "Airport Personnel", "FBO Personnel", "Gate Agent / CSR", "Ramp",
    "Vehicle Driver", "Observer", "Passenger", "Other / Unknown", "Other",
)

NO_SPECIFIC_ANOMALY = "No Specific Anomaly Occurred"
ANOMALY_SUBTYPES = {
    "Aircraft Equipment Problem": ("Critical", "Less Severe"),
    "Airspace Violation": ("All Types",),
    "ATC Issue": ("All Types",),
    "Flight Deck / Cabin / Aircraft Event": (
        "Illness / Injury", "Passenger Electronic Device", "Passenger Misconduct",
        "Smoke / Fire / Fumes / Odor", "Other / Unknown",
    ),
    "Conflict": (
        "NMAC", "Airborne Conflict", "Ground Conflict, Critical", "Ground Conflict, Less Severe",
    ),
    "Deviation - Altitude": (
        "Crossing Restriction Not Met", "Excursion From Assigned Altitude", "Overshoot",
        "Undershoot",
    ),
    "Deviation - Speed": ("All Types",),
    "Deviation - Track / Heading": ("All Types",),
    "Deviation / Discrepancy - Procedural": (
        "Clearance", "FAR", "Hazardous Material Violation", "Landing Without Clearance",
        "Maintenance", "MEL / CDL", "Published Material / Policy", "Security",
        "Unauthorized Flight Operations (UAS)", "Weight And Balance", "Other / Unknown",
    ),
    "Ground Excursion": ("Ramp", "Runway", "Taxiway"),
    "Ground Incursion": ("Ramp", "Runway", "Taxiway"),
    "Ground Event / Encounter": (
        "Aircraft", "FOD", "Fuel Issue", "Gear Up Landing", "Ground Equipment Issue",
        "Ground Strike - Aircraft", "Jet Blast", "Loss Of Aircraft Control",
        "Loss Of VLOS (UAS)", "Object", "Person / Animal / Bird", "Vehicle",
        "Weather / Turbulence", "Other / Unknown",
    ),
    "Inflight Event / Encounter": (
        "Aircraft", "Bird / Animal", "CFTT / CFIT", "Fly Away (UAS)", "Fuel Issue",
        "Laser", "Loss Of Aircraft Control", "Object", "Unstabilized Approach",
        "VFR In IMC", "Wake Vortex Encounter", "Weather / Turbulence", "Other / Unknown",
    ),
    NO_SPECIFIC_ANOMALY: ("All Types", "Unwanted Situation"),
}
ANOMALIES = tuple(
    f"{category} {subtype}"
    for category, subtypes in ANOMALY_SUBTYPES.items()
    for subtype in subtypes
)
