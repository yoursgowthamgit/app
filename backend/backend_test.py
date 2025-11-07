import requests
import sys
import os
from datetime import datetime

class ATGSTester:
    def __init__(self, base_url="https://timeplan-hub-2.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.admin_token = None
        self.faculty_token = None
        self.student_token = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        
        # Store created IDs for cleanup
        self.admin_user = None
        self.faculty_user = None
        self.student_user = None
        self.timetable_id = None

    def log_result(self, test_name, passed, message=""):
        """Log test result"""
        self.tests_run += 1
        if passed:
            self.tests_passed += 1
            status = "✅ PASSED"
        else:
            status = "❌ FAILED"
        
        result = f"{status} - {test_name}"
        if message:
            result += f": {message}"
        
        print(result)
        self.test_results.append({
            "test": test_name,
            "passed": passed,
            "message": message
        })
        return passed

    def run_test(self, name, method, endpoint, expected_status, data=None, files=None, token=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {}
        
        if token:
            headers['Authorization'] = f'Bearer {token}'
        
        if data and not files:
            headers['Content-Type'] = 'application/json'

        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                if files:
                    response = requests.post(url, files=files, headers=headers, timeout=10)
                else:
                    response = requests.post(url, json=data, headers=headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)

            success = response.status_code == expected_status
            
            if success:
                self.log_result(name, True, f"Status: {response.status_code}")
                try:
                    return True, response.json()
                except:
                    return True, {}
            else:
                self.log_result(name, False, f"Expected {expected_status}, got {response.status_code} - {response.text[:200]}")
                return False, {}

        except Exception as e:
            self.log_result(name, False, f"Error: {str(e)}")
            return False, {}

    def test_register_admin(self):
        """Test admin registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        data = {
            "email": f"admin_{timestamp}@test.edu",
            "password": "Admin@123",
            "name": "Test Admin",
            "role": "admin",
            "department": "Computer Science"
        }
        
        success, response = self.run_test(
            "Admin Registration",
            "POST",
            "auth/register",
            200,
            data=data
        )
        
        if success and 'access_token' in response:
            self.admin_token = response['access_token']
            self.admin_user = response.get('user', {})
            return True
        return False

    def test_register_faculty(self):
        """Test faculty registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        data = {
            "email": f"faculty_{timestamp}@test.edu",
            "password": "Faculty@123",
            "name": "Test Faculty",
            "role": "faculty",
            "department": "Computer Science"
        }
        
        success, response = self.run_test(
            "Faculty Registration",
            "POST",
            "auth/register",
            200,
            data=data
        )
        
        if success and 'access_token' in response:
            self.faculty_token = response['access_token']
            self.faculty_user = response.get('user', {})
            return True
        return False

    def test_register_student(self):
        """Test student registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        data = {
            "email": f"student_{timestamp}@test.edu",
            "password": "Student@123",
            "name": "Test Student",
            "role": "student",
            "department": "Computer Science"
        }
        
        success, response = self.run_test(
            "Student Registration",
            "POST",
            "auth/register",
            200,
            data=data
        )
        
        if success and 'access_token' in response:
            self.student_token = response['access_token']
            self.student_user = response.get('user', {})
            return True
        return False

    def test_login(self):
        """Test login with admin credentials"""
        if not self.admin_user:
            return False
        
        data = {
            "email": self.admin_user['email'],
            "password": "Admin@123"
        }
        
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data=data
        )
        
        return success and 'access_token' in response

    def test_get_me(self):
        """Test get current user"""
        success, response = self.run_test(
            "Get Current User",
            "GET",
            "auth/me",
            200,
            token=self.admin_token
        )
        
        return success and response.get('role') == 'admin'

    def test_upload_courses(self):
        """Test uploading courses CSV"""
        csv_path = '/app/sample_data/courses.csv'
        
        if not os.path.exists(csv_path):
            self.log_result("Upload Courses", False, "CSV file not found")
            return False
        
        with open(csv_path, 'rb') as f:
            files = {'file': ('courses.csv', f, 'text/csv')}
            success, response = self.run_test(
                "Upload Courses CSV",
                "POST",
                "courses/upload",
                200,
                files=files,
                token=self.admin_token
            )
        
        return success

    def test_upload_faculty(self):
        """Test uploading faculty CSV"""
        csv_path = '/app/sample_data/faculty.csv'
        
        if not os.path.exists(csv_path):
            self.log_result("Upload Faculty", False, "CSV file not found")
            return False
        
        with open(csv_path, 'rb') as f:
            files = {'file': ('faculty.csv', f, 'text/csv')}
            success, response = self.run_test(
                "Upload Faculty CSV",
                "POST",
                "faculty/upload",
                200,
                files=files,
                token=self.admin_token
            )
        
        return success

    def test_upload_classrooms(self):
        """Test uploading classrooms CSV"""
        csv_path = '/app/sample_data/classrooms.csv'
        
        if not os.path.exists(csv_path):
            self.log_result("Upload Classrooms", False, "CSV file not found")
            return False
        
        with open(csv_path, 'rb') as f:
            files = {'file': ('classrooms.csv', f, 'text/csv')}
            success, response = self.run_test(
                "Upload Classrooms CSV",
                "POST",
                "classrooms/upload",
                200,
                files=files,
                token=self.admin_token
            )
        
        return success

    def test_get_courses(self):
        """Test getting courses"""
        success, response = self.run_test(
            "Get Courses",
            "GET",
            "courses",
            200,
            token=self.admin_token
        )
        
        if success:
            courses_count = len(response) if isinstance(response, list) else 0
            print(f"   Found {courses_count} courses")
            return courses_count > 0
        return False

    def test_get_faculty(self):
        """Test getting faculty"""
        success, response = self.run_test(
            "Get Faculty",
            "GET",
            "faculty",
            200,
            token=self.admin_token
        )
        
        if success:
            faculty_count = len(response) if isinstance(response, list) else 0
            print(f"   Found {faculty_count} faculty members")
            return faculty_count > 0
        return False

    def test_get_classrooms(self):
        """Test getting classrooms"""
        success, response = self.run_test(
            "Get Classrooms",
            "GET",
            "classrooms",
            200,
            token=self.admin_token
        )
        
        if success:
            classrooms_count = len(response) if isinstance(response, list) else 0
            print(f"   Found {classrooms_count} classrooms")
            return classrooms_count > 0
        return False

    def test_generate_timetable(self):
        """Test generating timetable"""
        data = {
            "name": "Test Timetable CS Sem 3",
            "department": "Computer Science",
            "semester": 3,
            "section": "A"
        }
        
        success, response = self.run_test(
            "Generate Timetable",
            "POST",
            "timetables/generate",
            200,
            data=data,
            token=self.admin_token
        )
        
        if success and 'id' in response:
            self.timetable_id = response['id']
            entries_count = len(response.get('entries', []))
            print(f"   Generated timetable with {entries_count} entries")
            return entries_count > 0
        return False

    def test_get_timetables(self):
        """Test getting all timetables"""
        success, response = self.run_test(
            "Get Timetables (Admin)",
            "GET",
            "timetables",
            200,
            token=self.admin_token
        )
        
        if success:
            tt_count = len(response) if isinstance(response, list) else 0
            print(f"   Found {tt_count} timetables")
            return tt_count > 0
        return False

    def test_get_timetable_by_id(self):
        """Test getting specific timetable"""
        if not self.timetable_id:
            self.log_result("Get Timetable by ID", False, "No timetable ID available")
            return False
        
        success, response = self.run_test(
            "Get Timetable by ID",
            "GET",
            f"timetables/{self.timetable_id}",
            200,
            token=self.admin_token
        )
        
        return success and response.get('id') == self.timetable_id

    def test_publish_timetable(self):
        """Test publishing timetable"""
        if not self.timetable_id:
            self.log_result("Publish Timetable", False, "No timetable ID available")
            return False
        
        success, response = self.run_test(
            "Publish Timetable",
            "PUT",
            f"timetables/{self.timetable_id}/publish",
            200,
            token=self.admin_token
        )
        
        return success

    def test_faculty_schedule(self):
        """Test faculty viewing their schedule"""
        success, response = self.run_test(
            "Get Faculty Schedule",
            "GET",
            "faculty/my-schedule",
            200,
            token=self.faculty_token
        )
        
        # Faculty might not have classes yet if they're not in the CSV
        # So we just check if the endpoint works
        return success

    def test_student_timetables(self):
        """Test student viewing published timetables"""
        success, response = self.run_test(
            "Get Student Timetables",
            "GET",
            "timetables",
            200,
            token=self.student_token
        )
        
        if success:
            # Students should see published timetables
            tt_count = len(response) if isinstance(response, list) else 0
            print(f"   Student can see {tt_count} published timetables")
            return True
        return False

    def test_delete_timetable(self):
        """Test deleting timetable"""
        if not self.timetable_id:
            self.log_result("Delete Timetable", False, "No timetable ID available")
            return False
        
        success, response = self.run_test(
            "Delete Timetable",
            "DELETE",
            f"timetables/{self.timetable_id}",
            200,
            token=self.admin_token
        )
        
        return success

    def run_all_tests(self):
        """Run all tests in sequence"""
        print("\n" + "="*60)
        print("🚀 Starting ATGS Backend API Tests")
        print("="*60)
        
        # Authentication Tests
        print("\n📝 AUTHENTICATION TESTS")
        print("-" * 60)
        if not self.test_register_admin():
            print("❌ Admin registration failed - stopping tests")
            return False
        
        if not self.test_register_faculty():
            print("⚠️  Faculty registration failed")
        
        if not self.test_register_student():
            print("⚠️  Student registration failed")
        
        self.test_login()
        self.test_get_me()
        
        # Data Upload Tests
        print("\n📤 DATA UPLOAD TESTS")
        print("-" * 60)
        self.test_upload_courses()
        self.test_upload_faculty()
        self.test_upload_classrooms()
        
        # Data Retrieval Tests
        print("\n📥 DATA RETRIEVAL TESTS")
        print("-" * 60)
        if not self.test_get_courses():
            print("⚠️  No courses found - timetable generation may fail")
        
        if not self.test_get_faculty():
            print("⚠️  No faculty found - timetable generation may fail")
        
        if not self.test_get_classrooms():
            print("⚠️  No classrooms found - timetable generation may fail")
        
        # Timetable Tests
        print("\n📅 TIMETABLE TESTS")
        print("-" * 60)
        if not self.test_generate_timetable():
            print("❌ Timetable generation failed - skipping remaining timetable tests")
        else:
            self.test_get_timetables()
            self.test_get_timetable_by_id()
            self.test_publish_timetable()
            
            # Role-specific tests
            print("\n👥 ROLE-SPECIFIC TESTS")
            print("-" * 60)
            self.test_faculty_schedule()
            self.test_student_timetables()
            
            # Cleanup
            print("\n🧹 CLEANUP TESTS")
            print("-" * 60)
            self.test_delete_timetable()
        
        # Print Summary
        print("\n" + "="*60)
        print("📊 TEST SUMMARY")
        print("="*60)
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {self.tests_run - self.tests_passed}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        print("="*60)
        
        return self.tests_passed == self.tests_run

def main():
    tester = ATGSTester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
