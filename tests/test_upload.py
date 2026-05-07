import pytest
from upload import upload_pbn

def test_upload():
    result = upload_pbn("test_data/250805.pbn")
    print(result.text)
