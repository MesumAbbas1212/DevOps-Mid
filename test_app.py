import json
import os
import pytest
import app as app_module


@pytest.fixture
def client(tmp_path, monkeypatch):
    data_dir = tmp_path / 'data'
    monkeypatch.setattr(app_module, 'DATA_DIR', str(data_dir))
    monkeypatch.setattr(app_module, 'SUBMISSIONS_FILE', str(data_dir / 'submissions.json'))
    app_module.app.config['TESTING'] = True
    with app_module.app.test_client() as client:
        yield client


def test_complete_details_valid_url_saved(client):
    """Test case 1: Complete details and a valid submission URL - submission saved and appears"""
    response = client.post('/', data={
        'name': 'John Doe',
        'reg_no': 'FA20-BCS-001',
        'assignment_title': 'Lab 1',
        'submission_url': 'https://github.com/john/lab1'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b'John Doe' in response.data
    assert b'FA20-BCS-001' in response.data


def test_missing_registration_number_rejected(client):
    """Test case 2: Missing registration number - submission rejected with validation message"""
    response = client.post('/', data={
        'name': 'Jane Doe',
        'reg_no': '',
        'assignment_title': 'Lab 2',
        'submission_url': 'https://github.com/jane/lab2'
    })
    assert response.status_code == 200
    assert b'Registration number is required' in response.data or b'required' in response.data.lower()
    assert not os.path.exists(app_module.SUBMISSIONS_FILE)


def test_invalid_submission_url_rejected(client):
    """Test case 3: Invalid submission URL - submission rejected and not saved"""
    response = client.post('/', data={
        'name': 'Bob Smith',
        'reg_no': 'FA20-BCS-002',
        'assignment_title': 'Lab 3',
        'submission_url': 'not-a-valid-url'
    })
    assert response.status_code == 200
    assert b'Invalid submission URL' in response.data or b'Invalid' in response.data
    assert not os.path.exists(app_module.SUBMISSIONS_FILE)
