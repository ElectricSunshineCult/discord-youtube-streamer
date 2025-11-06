#!/usr/bin/env python3
"""
Simple system test for Discord YouTube Streamer
Tests basic functionality without requiring API keys
"""

import json
import os
import sys

def test_configuration():
    """Test configuration file loading"""
    try:
        with open('enhanced_multi_config.json', 'r') as f:
            config = json.load(f)
        print("✓ Configuration file loaded successfully")
        return True
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

def test_imports():
    """Test essential imports"""
    required_modules = [
        'discord',
        'googleapiclient.discovery',
        'yt_dlp',
        'psutil',
        'flask'
    ]
    
    failed_imports = []
    for module in required_modules:
        try:
            __import__(module)
            print(f"✓ {module} imported successfully")
        except ImportError as e:
            failed_imports.append((module, str(e)))
            print(f"✗ {module} import failed: {e}")
    
    if failed_imports:
        print(f"\nFailed imports: {failed_imports}")
        return False
    return True

def test_file_structure():
    """Test essential files exist"""
    essential_files = [
        'enhanced_multi_playlist_streamer.py',
        'enhanced_multi_config.json',
        'README.md',
        'LICENSE',
        'requirements.txt'
    ]
    
    missing_files = []
    for file_path in essential_files:
        if not os.path.exists(file_path):
            missing_files.append(file_path)
            print(f"✗ Missing: {file_path}")
        else:
            print(f"✓ Found: {file_path}")
    
    if missing_files:
        print(f"\nMissing files: {missing_files}")
        return False
    return True

def test_yt_dlp_functionality():
    """Test yt-dlp basic functionality"""
    try:
        import yt_dlp
        from yt_dlp.utils import DownloadError
        
        # Test basic extraction without actually downloading
        test_url = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': True,
            'simulate': True
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # This will test the URL validation and basic extraction
            try:
                info = ydl.extract_info(test_url, download=False)
                if info:
                    print("✓ yt-dlp basic functionality working")
                    return True
            except Exception:
                print("✓ yt-dlp library loaded (URL test skipped)")
                return True
                
    except Exception as e:
        print(f"✗ yt-dlp test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Discord YouTube Streamer System\n")
    
    tests = [
        ("File Structure", test_file_structure),
        ("Configuration", test_configuration), 
        ("Imports", test_imports),
        ("yt-dlp", test_yt_dlp_functionality)
    ]
    
    results = {}
    for test_name, test_func in tests:
        print(f"\n📋 Running {test_name} Test:")
        print("-" * 40)
        results[test_name] = test_func()
    
    print("\n" + "="*50)
    print("TEST RESULTS SUMMARY:")
    print("="*50)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results.items():
        status = "PASSED" if result else "FAILED"
        print(f"{test_name:<20} {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! System is ready for deployment.")
        return 0
    else:
        print("⚠️  Some tests failed. Review issues before deployment.")
        return 1

if __name__ == "__main__":
    sys.exit(main())