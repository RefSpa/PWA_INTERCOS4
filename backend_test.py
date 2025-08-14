import requests
import sys
import io
import csv
from datetime import datetime

class ComprehensiveAPITester:
    def __init__(self, base_url="https://intragroup-app.preview.emergentagent.com"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.auth_token = None

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        default_headers = {'Content-Type': 'application/json'}
        
        if headers:
            default_headers.update(headers)
        
        if self.auth_token and 'Authorization' not in default_headers:
            default_headers['Authorization'] = f"Bearer {self.auth_token}"

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=default_headers, timeout=15)
            elif method == 'POST':
                if files:
                    # Remove Content-Type for file uploads
                    file_headers = {k: v for k, v in default_headers.items() if k != 'Content-Type'}
                    response = requests.post(url, data=data, files=files, headers=file_headers, timeout=15)
                else:
                    response = requests.post(url, json=data, headers=default_headers, timeout=15)
            elif method == 'DELETE':
                response = requests.delete(url, headers=default_headers, timeout=15)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {str(response_data)[:200]}...")
                except:
                    print(f"   Response: {response.text[:200]}...")
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                print(f"   Response: {response.text[:300]}...")

            return success, response.json() if success and response.text else {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    # Core API Tests
    def test_health_check(self):
        """Test health check endpoint"""
        success, response = self.run_test(
            "Health Check",
            "GET",
            "api/health",
            200
        )
        return success

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        success, response = self.run_test(
            "Root API Endpoint",
            "GET",
            "api/",
            200
        )
        return success

    # Authentication Tests
    def test_login(self):
        """Test login endpoint"""
        login_data = {
            "username": "admin",
            "password": "password",
            "entity": "ENT_001"
        }
        
        success, response = self.run_test(
            "User Login",
            "POST",
            "api/auth/login",
            200,
            data=login_data
        )
        
        if success and response.get('access_token'):
            self.auth_token = response['access_token']
            print(f"   🔑 Auth token obtained: {self.auth_token[:20]}...")
        
        return success

    def test_logout(self):
        """Test logout endpoint"""
        success, response = self.run_test(
            "User Logout",
            "POST",
            "api/auth/logout",
            200
        )
        return success

    # Dashboard Tests
    def test_dashboard_stats(self):
        """Test dashboard statistics"""
        success, response = self.run_test(
            "Dashboard Stats",
            "GET",
            "api/dashboard/stats?entity=ENT_001&period=2024-01",
            200
        )
        return success

    def test_entity_summaries(self):
        """Test entity summaries"""
        success, response = self.run_test(
            "Entity Summaries",
            "GET",
            "api/dashboard/entity-summaries?period=2024-01",
            200
        )
        return success

    def test_dashboard_alerts(self):
        """Test dashboard alerts"""
        success, response = self.run_test(
            "Dashboard Alerts",
            "GET",
            "api/dashboard/alerts?entity=ENT_001",
            200
        )
        return success

    # Operations/Rows Tests
    def test_get_rows(self):
        """Test getting rows/operations"""
        success, response = self.run_test(
            "Get Rows/Operations",
            "GET",
            "api/rows?periode=2024-01&entite=ENT_001",
            200
        )
        return success

    def test_create_row(self):
        """Test creating a row/operation"""
        row_data = {
            "declaration_id": "test-declaration-001",
            "contrepartie": "ENT_002",
            "reference": "REF-TEST-001",
            "nature": "Vente",
            "compteLocal": "411000",
            "compteGroupe": "411000",
            "date": "2024-01-15T00:00:00Z",
            "montantLocal": 15000.50,
            "devise": "MAD",
            "taux": 1.0,
            "montantMAD": 15000.50,
            "commentaire": "Test operation"
        }
        
        success, response = self.run_test(
            "Create Row/Operation",
            "POST",
            "api/rows",
            200,
            data=row_data
        )
        
        # Store the created row ID for deletion test
        if success and response.get('data', {}).get('id'):
            self.created_row_id = response['data']['id']
        
        return success

    def test_delete_row(self):
        """Test deleting a row/operation"""
        if not hasattr(self, 'created_row_id'):
            print("   ⚠️  Skipping delete test - no row ID available")
            return True
            
        success, response = self.run_test(
            "Delete Row/Operation",
            "DELETE",
            f"api/rows/{self.created_row_id}",
            200
        )
        return success

    # File Import Test
    def test_file_import(self):
        """Test file import functionality"""
        # Create a simple CSV test file
        csv_content = """contrepartie,reference,nature,compteLocal,compteGroupe,date,montantLocal
ENT_002,REF-CSV-001,Achat,411000,411000,2024-01-15,5000.00
ENT_003,REF-CSV-002,Vente,412000,412000,2024-01-16,7500.25"""
        
        csv_file = io.StringIO(csv_content)
        files = {'file': ('test_import.csv', csv_file.getvalue(), 'text/csv')}
        form_data = {
            'entity': 'ENT_001',
            'period': '2024-01'
        }
        
        success, response = self.run_test(
            "File Import (CSV)",
            "POST",
            "api/import",
            200,
            data=form_data,
            files=files
        )
        return success

    # Declaration Management Tests
    def test_submit_declaration(self):
        """Test declaration submission"""
        submission_data = {
            "entity": "ENT_001",
            "period": "2024-01"
        }
        
        success, response = self.run_test(
            "Submit Declaration",
            "POST",
            "api/submit",
            200,
            data=submission_data
        )
        return success

    def test_validate_declaration(self):
        """Test declaration validation"""
        validation_data = {
            "entity": "ENT_001",
            "period": "2024-01"
        }
        
        success, response = self.run_test(
            "Validate Declaration",
            "POST",
            "api/validate",
            200,
            data=validation_data
        )
        return success

    def test_get_submission_status(self):
        """Test getting submission status"""
        success, response = self.run_test(
            "Get Submission Status",
            "GET",
            "api/submissions/ENT_001/2024-01",
            200
        )
        return success

    # Reconciliation Test
    def test_reconcile_entities(self):
        """Test entity reconciliation"""
        reconciliation_data = {
            "entityA": "ENT_001",
            "entityB": "ENT_002",
            "period": "2024-01"
        }
        
        success, response = self.run_test(
            "Reconcile Entities",
            "POST",
            "api/reconcile",
            200,
            data=reconciliation_data
        )
        return success

    # Audit Test
    def test_audit_logs(self):
        """Test audit logs retrieval"""
        success, response = self.run_test(
            "Get Audit Logs",
            "GET",
            "api/audit?entity=ENT_001&page=1&limit=10",
            200
        )
        return success

    # Legacy Status Tests (for compatibility)
    def test_create_status_check(self):
        """Test creating a status check"""
        test_data = {
            "client_name": f"test_client_{datetime.now().strftime('%H%M%S')}"
        }
        
        success, response = self.run_test(
            "Create Status Check",
            "POST",
            "api/status",
            200,
            data=test_data
        )
        return response.get('id') if success else None

    def test_get_status_checks(self):
        """Test getting all status checks"""
        success, response = self.run_test(
            "Get Status Checks",
            "GET",
            "api/status",
            200
        )
        return success


def main():
    print("🚀 Starting Comprehensive Backend API Tests...")
    print("=" * 60)
    
    # Setup
    tester = ComprehensiveAPITester()
    
    # Test results tracking
    test_results = {}
    
    print("\n📋 Testing Core API Endpoints...")
    
    # Core API Tests
    test_results['health_check'] = tester.test_health_check()
    test_results['root_endpoint'] = tester.test_root_endpoint()
    
    print("\n🔐 Testing Authentication...")
    
    # Authentication Tests
    test_results['login'] = tester.test_login()
    test_results['logout'] = tester.test_logout()
    
    print("\n📊 Testing Dashboard APIs...")
    
    # Dashboard Tests
    test_results['dashboard_stats'] = tester.test_dashboard_stats()
    test_results['entity_summaries'] = tester.test_entity_summaries()
    test_results['dashboard_alerts'] = tester.test_dashboard_alerts()
    
    print("\n📝 Testing Operations/Rows APIs...")
    
    # Operations Tests
    test_results['get_rows'] = tester.test_get_rows()
    test_results['create_row'] = tester.test_create_row()
    test_results['delete_row'] = tester.test_delete_row()
    
    print("\n📁 Testing File Import...")
    
    # File Import Test
    test_results['file_import'] = tester.test_file_import()
    
    print("\n📋 Testing Declaration Management...")
    
    # Declaration Tests
    test_results['submit_declaration'] = tester.test_submit_declaration()
    test_results['validate_declaration'] = tester.test_validate_declaration()
    test_results['submission_status'] = tester.test_get_submission_status()
    
    print("\n🔄 Testing Reconciliation...")
    
    # Reconciliation Test
    test_results['reconcile_entities'] = tester.test_reconcile_entities()
    
    print("\n📋 Testing Audit...")
    
    # Audit Test
    test_results['audit_logs'] = tester.test_audit_logs()
    
    print("\n🔧 Testing Legacy Status APIs...")
    
    # Legacy Status Tests
    status_id = tester.test_create_status_check()
    test_results['create_status'] = status_id is not None
    test_results['get_status'] = tester.test_get_status_checks()
    
    # Print detailed results
    print("\n" + "=" * 60)
    print("📊 DETAILED TEST RESULTS")
    print("=" * 60)
    
    categories = {
        "Core APIs": ['health_check', 'root_endpoint'],
        "Authentication": ['login', 'logout'],
        "Dashboard": ['dashboard_stats', 'entity_summaries', 'dashboard_alerts'],
        "Operations": ['get_rows', 'create_row', 'delete_row'],
        "File Import": ['file_import'],
        "Declarations": ['submit_declaration', 'validate_declaration', 'submission_status'],
        "Reconciliation": ['reconcile_entities'],
        "Audit": ['audit_logs'],
        "Legacy Status": ['create_status', 'get_status']
    }
    
    for category, tests in categories.items():
        print(f"\n{category}:")
        for test in tests:
            status = "✅ PASS" if test_results.get(test, False) else "❌ FAIL"
            print(f"  {test.replace('_', ' ').title()}: {status}")
    
    # Overall summary
    print("\n" + "=" * 60)
    print(f"📊 OVERALL RESULTS: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All backend tests passed!")
        return 0
    else:
        failed_tests = tester.tests_run - tester.tests_passed
        print(f"⚠️  {failed_tests} backend tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())