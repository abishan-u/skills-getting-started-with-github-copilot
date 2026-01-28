"""Test cases for FastAPI endpoints"""

import pytest


class TestRootEndpoint:
    """Tests for the root endpoint"""
    
    def test_root_redirect(self, client):
        """Test that root endpoint redirects to static index.html"""
        response = client.get("/", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == "/static/index.html"


class TestGetActivities:
    """Tests for the /activities endpoint"""
    
    def test_get_activities_returns_dict(self, client, reset_activities):
        """Test that /activities returns a dictionary"""
        response = client.get("/activities")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
    
    def test_get_activities_has_required_activities(self, client, reset_activities):
        """Test that /activities returns all required activities"""
        response = client.get("/activities")
        data = response.json()
        
        required_activities = [
            "Basketball Team",
            "Swimming Club",
            "Art Club",
            "Drama Society",
            "Math Olympiad",
            "Science Club",
            "Chess Club",
            "Programming Class",
            "Gym Class"
        ]
        
        for activity in required_activities:
            assert activity in data
    
    def test_activity_has_required_fields(self, client, reset_activities):
        """Test that each activity has required fields"""
        response = client.get("/activities")
        data = response.json()
        
        required_fields = ["description", "schedule", "max_participants", "participants"]
        
        for activity_name, activity_data in data.items():
            for field in required_fields:
                assert field in activity_data, f"{field} missing from {activity_name}"
    
    def test_get_activities_shows_existing_participants(self, client, reset_activities):
        """Test that /activities returns existing participants"""
        response = client.get("/activities")
        data = response.json()
        
        assert "michael@mergington.edu" in data["Chess Club"]["participants"]
        assert "daniel@mergington.edu" in data["Chess Club"]["participants"]
        assert "emma@mergington.edu" in data["Programming Class"]["participants"]


class TestSignupEndpoint:
    """Tests for the /activities/{activity_name}/signup endpoint"""
    
    def test_signup_successful(self, client, reset_activities):
        """Test successful signup for an activity"""
        response = client.post(
            "/activities/Basketball%20Team/signup",
            params={"email": "student@mergington.edu"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Signed up" in data["message"]
    
    def test_signup_adds_participant(self, client, reset_activities):
        """Test that signup adds participant to activity"""
        email = "newstudent@mergington.edu"
        client.post(
            "/activities/Basketball%20Team/signup",
            params={"email": email}
        )
        
        response = client.get("/activities")
        data = response.json()
        assert email in data["Basketball Team"]["participants"]
    
    def test_signup_nonexistent_activity(self, client, reset_activities):
        """Test signup for nonexistent activity returns 404"""
        response = client.post(
            "/activities/Nonexistent%20Activity/signup",
            params={"email": "student@mergington.edu"}
        )
        assert response.status_code == 404
        assert "Activity not found" in response.json()["detail"]
    
    def test_signup_duplicate_student(self, client, reset_activities):
        """Test that duplicate signup returns 400 error"""
        email = "duplicate@mergington.edu"
        
        # First signup
        client.post(
            "/activities/Art%20Club/signup",
            params={"email": email}
        )
        
        # Duplicate signup
        response = client.post(
            "/activities/Art%20Club/signup",
            params={"email": email}
        )
        assert response.status_code == 400
        assert "already signed up" in response.json()["detail"]
    
    def test_signup_multiple_students_same_activity(self, client, reset_activities):
        """Test that multiple different students can sign up for same activity"""
        email1 = "student1@mergington.edu"
        email2 = "student2@mergington.edu"
        
        response1 = client.post(
            "/activities/Swimming%20Club/signup",
            params={"email": email1}
        )
        response2 = client.post(
            "/activities/Swimming%20Club/signup",
            params={"email": email2}
        )
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        response = client.get("/activities")
        data = response.json()
        assert email1 in data["Swimming Club"]["participants"]
        assert email2 in data["Swimming Club"]["participants"]
    
    def test_signup_same_student_different_activities(self, client, reset_activities):
        """Test that same student can sign up for different activities"""
        email = "student@mergington.edu"
        
        response1 = client.post(
            "/activities/Drama%20Society/signup",
            params={"email": email}
        )
        response2 = client.post(
            "/activities/Science%20Club/signup",
            params={"email": email}
        )
        
        assert response1.status_code == 200
        assert response2.status_code == 200
        
        response = client.get("/activities")
        data = response.json()
        assert email in data["Drama Society"]["participants"]
        assert email in data["Science Club"]["participants"]
    
    def test_signup_url_encoded_email(self, client, reset_activities):
        """Test signup with URL encoded email"""
        response = client.post(
            "/activities/Math%20Olympiad/signup",
            params={"email": "test+alias@mergington.edu"}
        )
        assert response.status_code == 200
    
    def test_signup_response_message_format(self, client, reset_activities):
        """Test that signup response has correct message format"""
        email = "test@mergington.edu"
        response = client.post(
            "/activities/Chess%20Club/signup",
            params={"email": email}
        )
        data = response.json()
        assert f"Signed up {email}" in data["message"]
        assert "Chess Club" in data["message"]


class TestActivityConstraints:
    """Tests for activity constraints and business logic"""
    
    def test_max_participants_constraint(self, client, reset_activities):
        """Test that max_participants is enforced"""
        response = client.get("/activities")
        data = response.json()
        
        # Verify max_participants is set for all activities
        for activity_name, activity_data in data.items():
            assert activity_data["max_participants"] > 0
            assert activity_data["max_participants"] >= len(activity_data["participants"])
    
    def test_participants_within_max(self, client, reset_activities):
        """Test that current participants don't exceed max for initial activities"""
        response = client.get("/activities")
        data = response.json()
        
        for activity_name, activity_data in data.items():
            assert len(activity_data["participants"]) <= activity_data["max_participants"], \
                f"{activity_name} has too many participants"
