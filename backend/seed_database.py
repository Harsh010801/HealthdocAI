#!/usr/bin/env python3
"""
seed_database.py - Populate database with pre-classified health documents

Generates 25-30 realistic health document samples across all categories,
classifies them using the classifier, and stores results in SQLite.
"""

from loguru import logger
from datetime import datetime, timedelta
import random

from classifier import get_classifier
from text_processor import get_processor
from database import init_db, insert_classification, get_total_count


# ─────────────────────────────────────────────────────────────
#  Sample Health Document Templates
# ─────────────────────────────────────────────────────────────

SAMPLE_DOCUMENTS =  [
    # TB Control documents
    {
        "filename": "NTEP_Annual_Report_2023.pdf",
        "text": """National Tuberculosis Elimination Programme Annual Report 2023.
The NTEP has achieved significant progress in TB case detection and treatment.
Under the revised National TB Control Programme (RNTCP), active case finding (ACF)
was intensified across 500 high-burden districts. The program reported 2.6 million
TB notifications through the Ni-kshay portal. DOT therapy centers were expanded to
cover rural areas. Drug-resistant TB cases were managed through programmatic management
of drug-resistant TB (PMDT) facilities. Xpert MTB/RIF testing capacity was enhanced with
1,200 machines deployed nationwide. TB preventive treatment for contacts was initiated
for 450,000 individuals. ASHA workers conducted door-to-door screening reaching
12 million households."""
    },
    {
        "filename": "MDR_TB_Treatment_Guidelines.pdf",
        "text": """Guidelines for management of Multi-Drug Resistant Tuberculosis cases.
This document outlines the standard treatment regimen for MDR-TB under NTEP guidelines.
Patients with rifampicin resistance detected through Xpert MTB/RIF should be initiated
on longer MDR-TB regimens containing bedaquiline, linezolid, and levofloxacin. Treatment
duration extends to 18-20 months with intensive monitoring. Drug susceptibility testing
must be performed at designated intermediate reference laboratories. Directly observed
treatment should be ensured throughout the course. Adverse drug reactions require
specialized management by trained medical officers."""
    },
    {
        "filename": "TB_Contact_Tracing_Protocol.pdf",
        "text": """Standard operating procedure for TB contact investigation and management.
All household contacts of bacteriologically confirmed pulmonary TB patients must be
screened within 7 days of diagnosis. Children under 6 years should receive TB preventive
therapy with isoniazid for 6 months. Symptomatic contacts undergo sputum examination
and chest X-ray. Index case details are recorded in the Ni-kshay portal with linkage
to contact information. ASHA workers facilitate contact screening at the household level."""
    },
    {
        "filename": "DOT_Center_Expansion_Plan.pdf",
        "text": """Proposal for expansion of Directly Observed Treatment (DOT) centers in tribal areas.
The plan aims to establish 250 additional DOT centers in high-burden tribal blocks to
improve treatment adherence. Each center will be managed by trained health workers with
monthly drug supplies. RNTCP district coordinators will supervise implementation. Budget
allocation includes infrastructure, human resources, and logistics. Expected outcomes
include 90% treatment success rate among notified TB patients."""
    },

    # Immunization documents
    {
        "filename": "UIP_Coverage_Report_Q4_2023.pdf",
        "text": """Universal Immunization Programme Quarterly Coverage Report.
Immunization coverage for BCG reached 95.2% nationally while DPT3 coverage stood at 91.8%.
Pentavalent vaccine was administered to 18.5 million children. Measles-Rubella campaign
vaccinated 42 million children across 15 states. Pulse Polio immunization rounds achieved
99.6% coverage with 174 million children immunized. The Mission Indradhanush intensified
drive targeted zero-dose children in 416 districts. Cold chain infrastructure was
strengthened with 5,000 ILR installations. AEFI surveillance detected 1,245 adverse
events with zero vaccine-related deaths. E-VIN system updated real-time vaccine stock
across 28,000 facilities."""
    },
    {
        "filename": "BCG_Vaccine_Supply_Plan.pdf",
        "text": """BCG vaccine procurement and distribution strategy for 2024.
Annual requirement estimated at 28 million doses to cover birth cohort and
older children. Vaccine supply will be procured from WHO pre-qualified manufacturers.
State vaccine stores will maintain buffer stock for 3 months. Distribution follows
GPS-enabled cold chain logistics. Vaccine vial monitors ensure potency during transport.
First-line health workers trained on proper reconstitution and administration techniques."""
    },
    {
        "filename": "Pentavalent_Vaccine_Introduction.pdf",
        "text": """Operational guidelines for pentavalent vaccine (DPT-Hep B-Hib) rollout.
The combination vaccine protects against diphtheria, pertussis, tetanus, hepatitis B,
and Haemophilus influenzae type b. Schedule includes three doses at 6, 10, and 14 weeks.
Training modules developed for ANMs and medical officers. Cold chain capacity assessment
completed across all states. Adverse event following immunization (AEFI) reporting
strengthened through dedicated helpline. Social mobilization campaigns target vaccine
hesitancy in urban slums."""
    },
    {
        "filename": "MCTS_Portal_User_Manual.pdf",
        "text": """Mother and Child Tracking System operational manual.
MCTS portal tracks pregnant women and children for timely immunization and antenatal care.
Registration begins at first ANC visit with unique ID generation. SMS reminders sent for
due vaccines and check-ups. ANMs update vaccination status through mobile application.
Dashboard provides real-time coverage data for program managers. Defaulter tracking
enables targeted follow-up by ASHAs. Integration with RCH portal ensures comprehensive
maternal health monitoring."""
    },

    # Mental Health documents
    {
        "filename": "NMHP_District_Action_Plan.pdf",
        "text": """National Mental Health Programme implementation plan for district level.
District Mental Health Programme establishes psychiatry services at district hospitals.
Tele-MANAS helpline provides 24/7 counseling across 36 languages. Community-based
rehabilitation for persons with severe mental illness integrated with NRHM. Training
of medical officers in Mental Health GAP Action Programme (mhGAP) underway. School mental
health program covers 5,000 schools with counselors. Anti-stigma campaigns conducted through
IEC materials. Linkage with disability certification for social security benefits."""
    },
    {
        "filename": "Tele_MANAS_Performance_Report.pdf",
        "text": """Tele Mental Health Assistance and Networking Across States - Six month report.
Tele-MANAS received 2.8 million calls with 87% connectivity rate. Common concerns
included anxiety disorders (32%), depression (28%), and stress-related conditions (18%).
Clinical psychologists provided evidence-based brief counseling sessions. High-risk cases
referred to District Mental Health Programme facilities. Quality assurance through call
monitoring and supervisor feedback. Integration with e-Sanjeevani platform for video
consultations. Expansion planned to cover all states by December 2024."""
    },
    {
        "filename": "School_Mental_Health_Program.pdf",
        "text": """Guidelines for school-based mental health promotion and suicide prevention.
Adolescent mental health integrated into school health program under Rashtriya Bal
Swasthya Karyakram (RBSK). Life skills education curriculum covers stress management,
emotional regulation, and coping strategies. Trained counselors deployed in government
schools for screening and support. Teacher sensitization workshops address mental
health stigma. Gatekeeper training enables school staff to identify at-risk students.
Referral pathways established to child psychiatry services."""
    },

    # Vector-Borne Disease documents
    {
        "filename": "NVBDCP_Malaria_Control_Strategy.pdf",
        "text": """National Vector Borne Disease Control Programme malaria elimination roadmap.
Malaria case incidence reduced by 83% since 2015 through intensified control measures.
Long-lasting insecticidal nets (LLINs) distributed to 45 million households in endemic areas.
Indoor residual spraying (IRS) conducted in tribal and forest-fringe villages. Rapid
diagnostic tests (RDTs) deployed for case detection by ASHA workers. Artemisinin-based
combination therapy (ACT) provided as first-line treatment. Active case detection through
mass screening campaigns in high-burden districts. Larval source management through
anti-larval operations in breeding sites. Entomological surveillance tracks vector
density and insecticide resistance."""
    },
    {
        "filename": "Dengue_Outbreak_Response_Plan.pdf",
        "text": """Preparedness and response plan for dengue outbreak management.
Dengue surveillance through sentinel hospitals and Integrated Disease Surveillance
Programme (IDSP). Vector control through source reduction and larvicide application
in water storage containers. Public awareness campaigns on eliminating mosquito breeding
sites during monsoon season. Fever surveillance clinics established in outbreak-prone
areas. NS1 antigen testing for early diagnosis. Fluid management protocol for dengue
shock syndrome. Inter-sectoral coordination with municipal corporations for sanitation
drives. Epidemic preparedness includes buffer stocks of IV fluids and diagnostic kits."""
    },
    {
        "filename": "IRS_Campaign_Implementation.pdf",
        "text": """Indoor residual spraying operations manual for malaria vector control.
IRS targets Anopheles mosquitoes in high malaria endemic areas. Synthetic pyrethroids
used as first-line insecticides with rotation to prevent resistance. Spray teams trained
on proper application techniques and safety precautions. Coverage verification through
household visits and wall stenciling. Social mobilization ensures community acceptance.
Beneficiary cards distributed to sprayed households. Post-spray entomological assessment
measures knock-down and mortality rates. Quality assurance through supervisory checks
and cone bioassays."""
    },
    {
        "filename": "LLIN_Distribution_Guidelines.pdf",
        "text": """Long-lasting insecticidal net mass distribution campaign standard operating procedure.
Universal coverage strategy targets one LLIN per two persons in endemic districts.
Household micro-planning ensures equitable distribution. Net distribution through
community mobilization events with IEC activities. Hang-up campaigns promote consistent
net usage. Post-campaign surveys assess coverage and utilization rates. Behavior change
communication addresses misconceptions about net safety. Integration with malaria case
management strengthens vector control impact."""
    },
    {
        "filename": "Chikungunya_Surveillance_Protocol.pdf",
        "text": """Chikungunya disease surveillance and vector control guidelines.
Chikungunya outbreaks reported through IDSP network with weekly reporting. Vector
Aedes aegypti and Aedes albopictus controlled through source reduction and space spray.
Laboratory confirmation through ELISA IgM testing at state public health laboratories.
Clinical management includes supportive care and symptomatic treatment. Source reduction
campaigns target peridomestic breeding sites. Community participation mobilized through
swachh bharat abhiyan. Entomological surveys map Aedes larval indices for risk
stratification."""
    },

    # Mixed/Cross-cutting documents
    {
        "filename": "Integrated_Health_Services_Model.pdf",
        "text": """Convergent model for integrated delivery of TB, immunization, and NCD services.
Health and Wellness Centers provide comprehensive primary care including TB screening,
routine immunization, and diabetes hypertension management. Common platform for RCH,
immunization, and communicable disease programs. Shared human resources optimize service
delivery. Integrated training modules for multipurpose workers. Common supervision
checklist streamlines monitoring visits. Unified health information system captures
program data. District health action plans align targets across programs."""
    },
    {
        "filename": "ASHA_Training_Module.pdf",
        "text": """Training manual for Accredited Social Health Activists covering multiple programs.
Module covers TB symptom screening and referral, immunization mobilization, mental health
awareness, and vector-borne disease prevention. ASHA incentive structure for TB
notifications, immunization coverage, and institutional deliveries. Performance-based
payments encourage quality service delivery. Support supervision by ANM and health worker.
Drug kit includes paracetamol, ORS, and IFA tablets. Reporting tools for HMIS data
collection across programs."""
    },
    {
        "filename": "District_Health_Action_Plan.pdf",
        "text": """Comprehensive annual health action plan for all national health programs.
Plan includes targets for TB elimination, full immunization coverage, mental health
services, malaria elimination, and maternal child health. Budget allocation across RCH,
VB DC, NTEP, and NCD programs. Human resource deployment for doctors, nurses, and health
workers. Infrastructure requirements including PHCs, CHCs, and sub-centers. Procurement
plan for vaccines, anti-TB drugs, anti-malarials, and diagnostics. Monitoring framework
with quarterly reviews and annual performance assessment."""
    },
    {
        "filename": "National_Health_Mission_Report.pdf",
        "text": """National Health Mission annual report covering program achievements.
NHM supports implementation of TB control, immunization, mental health, vector disease
control, and RCH programs. Maternal mortality ratio reduced to 103 per 100,000 live births.
Institutional delivery rate increased to 94%. Full immunization coverage reached 76.4%.
TB notification rate at 237 per 100,000 population. Malaria cases declined by 79%.
District Mental Health Program functional in 563 districts. Janani Suraksha Yojana
benefitted 10.2 million women. Incremental budget allocation strengthened health systems."""
    },

    # Additional documents for diverse scenarios
    {
        "filename": "Polio_Eradication_Strategy.pdf",
        "text": """Pulse Polio Immunization programme strategy for maintaining polio-free status.
National Polio Surveillance Project monitors acute flaccid paralysis cases. Environmental
surveillance detects poliovirus in sewage samples. Sub-national immunization days conducted
bi-annually. Vaccine-derived poliovirus surveillance through AFP case investigation.
Border vaccination booths prevent imported cases. High-risk area micro-plans target
mobile populations. Laboratory network confirms poliovirus through genomic sequencing.
Certification maintenance requires sustained high population immunity."""
    },
    {
        "filename": "JSY_Payment_Tracking_System.pdf",
        "text": """Janani Suraksha Yojana beneficiary payment system and immunization linkage.
Cash incentive for institutional delivery linked to first immunization visit. ASHA receives
payment for facilitating delivery and postnatal care. Mother-child protection card tracks
immunization schedule. Integration with MCTS portal enables payment verification. Bank
account seeding through Direct Benefit Transfer. Concurrent monitoring checks payment
delays and leakages. Beneficiary feedback through grievance redressal mechanism."""
    },
    {
        "filename": "Filariasis_Elimination_Campaign.pdf",
        "text": """Mass drug administration for lymphatic filariasis elimination.
Annual MDA rounds provide single-dose DEC and albendazole to entire eligible population
in endemic districts. Community mobilization through IEC campaigns and local influencers.
Drug distribution by volunteers under supervision of health workers. Coverage monitoring
through booth-level reports and validation surveys. Morbidity management for lymphedema
and hydrocele cases. Vector control of Culex mosquitoes through environmental sanitation.
Transmission assessment surveys determine elimination status."""
    },
    {
        "filename": "Depression_Screening_Protocol.pdf",
        "text": """Primary care screening for depression using Patient Health Questionnaire-9.
Protocol for systematic depression screening at health and wellness centers. PHQ-9
administered by trained nurses during routine consultations. Scores above threshold
trigger referral to medical officer for assessment. Mild-moderate depression managed
with brief behavioral activation. Severe cases referred to psychiatrist or Tele-MANAS
service. Follow-up schedules ensure treatment adherence. Integration with NCD clinics
for comorbid chronic diseases."""
    },
    {
        "filename": "Measles_Rubella_Campaign_Report.pdf",
        "text": """Measles-Rubella vaccination campaign coverage evaluation report.
Campaign achieved 95.7% coverage among target population of 9 months to 15 years. School-
based vaccination covered 38 million children. Outreach sessions reached un-enrolled and
dropout children. No severe AEFI cases reported. Social mobilization addressed vaccine
hesitancy concerns. Cold chain maintained through solar refrigerators. Post-campaign
coverage survey confirmed administrative data. Integration with supplementary immunization
activities for other antigens."""
    },
    {
        "filename": "Suicide_Prevention_Helpline.pdf",
        "text": """24-hour crisis helpline for suicide prevention and mental health support.
Kiran helpline (1800-599-0019) provides emotional support in 13 languages. Trained
counselors use evidence-based brief interventions. High-risk callers receive follow-up
calls and referrals. Integration with emergency services for imminent risk. Database
tracks call patterns and outcomes. Quality assurance through call recording and supervision.
Awareness campaigns promote helpline number through social media and print media."""
    },
    {
        "filename": "Kala_Azar_Elimination_Program.pdf",
        "text": """Visceral leishmaniasis (kala-azar) elimination initiative in endemic states.
Target to reduce incidence below 1 case per 10,000 population. Active case detection
through fever camps in endemic blocks. Liposomal amphotericin B as first-line treatment
in designated centers. Indoor residual spraying targets sandfly vector Phlebotomus
argentipes. IEC campaigns promote early care-seeking and vector control. Post-kala-azar
dermal leishmaniasis patients receive extended treatment. Monitoring through VL-PKDL
surveillance system."""
    },
    {
        "filename": "COVID_TB_Integration_Guidelines.pdf",
        "text": """Integrated approach for COVID-19 and tuberculosis screening and management.
Joint screening protocol for cough and fever at health facilities. Chest X-ray and
sputum examination for differential diagnosis. Infection control measures prevent
nosocomial transmission of both pathogens. Nutritional support for TB-COVID coinfected
patients. Home-based DOT during COVID lockdowns through family members. Ni-kshay portal
modified for COVID comorbidity tracking. Research on impact of COVID on TB outcomes
and case notifications."""
    },

    # Three more to reach 30 total
    {
        "filename": "Vitamin_A_Supplementation_Program.pdf",
        "text": """Vitamin A supplementation program integrated with immunization services.
Bi-annual rounds provide vitamin A to children aged 9-59 months. Integration with pulse
polio immunization days maximizes coverage. Purple and red capsules administered as per
age group. Home visits by ASHAs ensure dose completion. Coverage monitoring through
beneficiary cards and anganwadi registers. Impact assessment through child morbidity
and mortality indicators. Supply chain managed through ANM monthly indents."""
    },
    {
        "filename": "Leprosy_Case_Detection.pdf",
        "text": """National Leprosy Eradication Programme case detection and treatment protocol.
Leprosy suspects screened through ASHA referrals and special campaigns. Paucibacillary
and multibacillary cases treated with WHO-recommended multidrug therapy. Fixed duration
regimen ensures compliance and cure. Disability prevention through proper footwear and
self-care techniques. Stigma reduction campaigns promote social inclusion. Integration
with general health services at PHC level. Sustenance research on MB cases and grade-2
disabilities."""
    },
    {
        "filename": "Anemia_Mukt_Bharat_Strategy.pdf",
        "text": """Comprehensive anemia control strategy covering multiple life stages.
Weekly iron folic acid supplementation for adolescents through school health program.
Daily IFA for pregnant and lactating women through VHSND and ANC visits. Deworming
aligned with malaria prevention in endemic areas. Fortified foods distributed through
ICDS and mid-day meal schemes. Anemia testing using hemoglobin meters at health facilities.
Behavior change communication promotes iron-rich diet and citrus fruit consumption.
Convergence with WASH programs for improved sanitation."""
    },
]


def seed_comprehensive_data():
    """
    Seeds the database with 25-30 pre-classified documents.
    Uses the classifier to generate real predictions.
    """
    logger.info("🌱 Starting comprehensive database seeding...")

    # Initialize database
    init_db()

    # Check if database already has data
    existing_count = get_total_count()
    if existing_count >= 20:
        logger.info(f"Database already contains {existing_count} records. Skipping seed.")
        return

    # Initialize classifier and processor
    logger.info("Loading classifier for document processing...")
    classifier = get_classifier()
    processor = get_processor()

    # Track statistics
    seeded_count = 0
    label_counts = {
        "TB_Control": 0,
        "Immunization": 0,
        "Mental_Health": 0,
        "Vector_Borne_Disease": 0,
    }

    # Process each document
    for doc in SAMPLE_DOCUMENTS:
        try:
            filename = doc["filename"]
            text = doc["text"]

            logger.info(f"📄 Processing: {filename}")

            # Clean text
            cleaned_text = processor.clean(text)

            # Classify document
            result = classifier.classify(cleaned_text, apply_boost=True)

            # Insert into database
            insert_classification(
                filename=filename,
                raw_text=cleaned_text[:1000],  # Store first 1000 chars
                primary_label=result.primary_label,
                confidence=result.confidence,
                all_scores=result.all_scores,
                method=result.method,
            )

            seeded_count += 1
            label_counts[result.primary_label] = label_counts.get(result.primary_label, 0) + 1

            logger.success(
                f"✅ {filename} → {result.primary_label} (confidence: {result.confidence:.2f})"
            )

        except Exception as e:
            logger.error(f"❌ Failed to process {doc['filename']}: {e}")
            continue

    # Log summary
    logger.success(f"\n🎉 Seeding complete!")
    logger.info(f"📊 Total documents seeded: {seeded_count}")
    logger.info(f"📈 Label distribution:")
    for label, count in sorted(label_counts.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / seeded_count * 100) if seeded_count > 0 else 0
        logger.info(f"   • {label}: {count} ({percentage:.1f}%)")


if __name__ == "__main__":
    seed_comprehensive_data()
