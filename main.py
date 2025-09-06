from openai import OpenAI
# api key goes in the argument to the OpenAI method but I removed it so it will not function without an api key and purchased tokens
client = OpenAI()
import pandas as pd


# Sample Inputs (as multiline strings)
requirements_text = """
REQ-001: System shall activate brakes within 100ms of obstacle detection
REQ-002: System shall log error codes for all fault conditions
REQ-003: System shall transmit test results securely over Bluetooth
REQ-004: User interface shall display battery status in real-time
REQ-005: System shall trigger audible alarm if brake pressure is low
"""

test_cases_text = """
TC-001: Verify brake activation on obstacle detection within 100ms
TC-002: Verify error codes are logged for sensor faults
TC-003: Test secure Bluetooth transmission of test data
TC-004: Check UI shows current battery level
TC-005: Test audible alarm triggers on low brake pressure
TC-006: Verify system recovery from sensor fault (no linked requirement)
"""

evidence_text = """
EV-001: /logs/TC-001_brake_activation.log (pass)
EV-002: /logs/TC-002_error_logging.txt (fail, missing some errors)
EV-003: /reports/TC-003_bluetooth_security.pdf (pass)
EV-004: /screenshots/TC-004_battery_display.png (pass)
EV-005: /audio/TC-005_alarm_test.wav (pass)
"""

# Parsing functions (unchanged)
def parse_entries(text):
    entries = {}
    for line in text.strip().split('\n'):
        if ':' in line:
            id_, desc = line.split(':', 1)
            entries[id_.strip()] = desc.strip()
    return entries

def parse_evidence(text):
    evidences = {}
    for line in text.strip().split('\n'):
        if ':' in line:
            id_, rest = line.split(':',1)
            rest = rest.strip()
            if '(' in rest and rest.endswith(')'):
                path = rest[:rest.rfind('(')].strip()
                status = rest[rest.rfind('(')+1:-1].strip()
            else:
                path = rest
                status = ''
            evidences[id_.strip()] = {'path': path, 'status': status}
    return evidences

# ChatGPT-based mapping function
def chatgpt_mapping(requirement_desc, test_case_desc):
    prompt = f"""
Given the requirement: "{requirement_desc}"
And the test case: "{test_case_desc}"
Answer with "Yes" if the test case verifies the requirement, otherwise "No".
"""
    response = client.responses.create(
        model="gpt-5",
        input=prompt
    )
    answer = response.output_text
    return answer.startswith('yes')

# Parse inputs
requirements = parse_entries(requirements_text)
test_cases = parse_entries(test_cases_text)
evidences = parse_evidence(evidence_text)

mapping = []
for req_id, req_desc in requirements.items():
    matched = False
    for tc_id, tc_desc in test_cases.items():
        # Use ChatGPT to decide if this test case matches the requirement
        if chatgpt_mapping(req_desc, tc_desc):
            # Find matching evidence by test case number
            ev_id = 'EV-' + tc_id.split('-')[1]
            evidence = evidences.get(ev_id, {'path':'', 'status':''})
            mapping.append({
                'Requirement ID': req_id,
                'Requirement Description': req_desc,
                'Test Case ID': tc_id,
                'Test Case Description': tc_desc,
                'Evidence Reference': f"{evidence['path']} ({evidence['status']})" if evidence['path'] else '',
                'Status': evidence['status'].capitalize() if evidence['status'] else 'Unknown'
            })
            matched = True
            break
    if not matched:
        mapping.append({
            'Requirement ID': req_id,
            'Requirement Description': req_desc,
            'Test Case ID': '',
            'Test Case Description': '',
            'Evidence Reference': '',
            'Status': 'No Test Case'
        })

# Detect test cases without matching requirements
for tc_id, tc_desc in test_cases.items():
    found = False
    for row in mapping:
        if row['Test Case ID'] == tc_id:
            found = True
            break
    if not found:
        mapping.append({
            'Requirement ID': '',
            'Requirement Description': '',
            'Test Case ID': tc_id,
            'Test Case Description': tc_desc,
            'Evidence Reference': '',
            'Status': 'No Requirement'
        })

# Create DataFrame
df = pd.DataFrame(mapping)

# Print Markdown table (useful for console or notebook)
print(df.to_markdown(index=False))

# Save CSV output
df.to_csv('traceability_matrix_chatgpt.csv', index=False)



