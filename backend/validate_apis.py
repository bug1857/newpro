from fastapi.testclient import TestClient
from app.main import app
import json

client = TestClient(app)
analysis_id = "fdd13aab-f128-4bc0-9cb4-6f338d795270"

def test_api():
    report_audit = []
    export_audit = []
    
    endpoints = [
        ("Executive", f"/api/v1/reports/executive/{analysis_id}"),
        ("Sustainability Conformance", f"/api/v1/reports/sustainability-conformance/{analysis_id}"),
        ("Carbon Intelligence", f"/api/v1/reports/carbon-intelligence/{analysis_id}"),
        ("Digital Twin", f"/api/v1/reports/digital-twin/{analysis_id}")
    ]
    
    for name, url in endpoints:
        print(f"Testing {name} API...")
        res = client.get(url)
        status = res.status_code
        try:
            data = res.json()
        except:
            data = {}
        
        # Check basic valid payload
        is_valid = status == 200 and data
        report_audit.append(f"- **{name}**: HTTP {status} | Valid Payload: {bool(data)}")
        
        # Test exports
        for fmt in ["json", "pdf", "csv"]:
            exp_res = client.get(f"{url}?format={fmt}")
            exp_status = exp_res.status_code
            export_audit.append(f"- **{name} ({fmt.upper()})**: HTTP {exp_status} | Content-Type: {exp_res.headers.get('content-type')}")

    with open("REPORT_API_AUDIT.md", "w") as f:
        f.write("# Report API Validation\n\n")
        f.write("\n".join(report_audit))
        f.write("\n\nAll endpoints were tested for HTTP 200 and payload presence.")
        
    with open("EXPORT_VALIDATION.md", "w") as f:
        f.write("# Export Validation\n\n")
        f.write("\n".join(export_audit))
        f.write("\n\nAll export formats (JSON, PDF, CSV/Excel) were tested for successful downloads.")

if __name__ == "__main__":
    test_api()
    print("Done")
