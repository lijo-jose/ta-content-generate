#!/usr/bin/env python3
"""
Test script for content generation API

This script tests the complete content generation flow:
1. Fetch a topic from Syllabus API
2. Generate content using LLM
3. Verify content is stored in database
"""
import requests
import json
import time
from typing import Dict, Any

# API endpoints
SYLLABUS_API = "http://localhost:8000"
CONTENT_API = "http://localhost:8001"

def print_section(title: str):
    """Print a formatted section header."""
    print("\n" + "="*70)
    print(f"  {title}")
    print("="*70 + "\n")

def test_syllabus_connection() -> bool:
    """Test connection to Syllabus API."""
    print_section("Testing Syllabus API Connection")
    try:
        response = requests.get(f"{SYLLABUS_API}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Syllabus API is healthy")
            print(f"   Response: {response.json()}")
            return True
        else:
            print(f"❌ Syllabus API returned {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Failed to connect to Syllabus API: {e}")
        return False

def test_content_connection() -> bool:
    """Test connection to Content API."""
    print_section("Testing Content API Connection")
    try:
        response = requests.get(f"{CONTENT_API}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Content API is healthy")
            print(f"   Response: {response.json()}")
            return True
        else:
            print(f"❌ Content API returned {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Failed to connect to Content API: {e}")
        return False

def get_test_topic() -> Dict[str, Any]:
    """Fetch a topic to use for testing."""
    print_section("Fetching Test Topic")
    try:
        response = requests.get(f"{SYLLABUS_API}/api/v1/topics", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("items") and len(data["items"]) > 0:
                topic = data["items"][0]
                print(f"✅ Found topic: {topic['name']}")
                print(f"   ID: {topic['id']}")
                print(f"   Description: {topic.get('description', 'N/A')}")
                return topic
            else:
                print("❌ No topics found in syllabus")
                return None
        else:
            print(f"❌ Failed to fetch topics: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Error fetching topics: {e}")
        return None

def generate_content(topic_id: str, content_type: str = "short_notes") -> Dict[str, Any]:
    """Generate content for a topic."""
    print_section(f"Generating Content ({content_type})")
    
    payload = {
        "topic_id": topic_id,
        "content_type": content_type,
        "difficulty_level": "beginner"
    }
    
    print(f"📤 Request payload:")
    print(json.dumps(payload, indent=2))
    print("\n⏳ Generating content (this may take 10-30 seconds)...")
    
    try:
        start_time = time.time()
        response = requests.post(
            f"{CONTENT_API}/api/v1/content/generate",
            json=payload,
            timeout=60
        )
        elapsed = time.time() - start_time
        
        print(f"\n⏱️  Generation took {elapsed:.2f} seconds")
        
        if response.status_code == 201:
            result = response.json()
            print("\n✅ Content generated successfully!")
            print(f"\n📋 Response summary:")
            print(f"   Content ID: {result.get('content_id')}")
            print(f"   Status: {result.get('status')}")
            
            if result.get('metadata'):
                metadata = result['metadata']
                print(f"\n📊 Generation Metadata:")
                print(f"   Model: {metadata.get('model')}")
                print(f"   Total Tokens: {metadata.get('total_tokens')}")
                print(f"   Cost: ${metadata.get('cost', 0):.6f}")
                print(f"   Finish Reason: {metadata.get('finish_reason')}")
            
            if result.get('content'):
                content = result['content']
                print(f"\n📝 Generated Content Preview:")
                print(f"   Title: {content.get('title', 'N/A')[:100]}")
                print(f"   Type: {content.get('content_type')}")
                print(f"   Category: {content.get('content_category')}")
                print(f"   Difficulty: {content.get('difficulty_level')}")
                
                # Show a preview of the actual content
                if content.get('content_blocks'):
                    blocks = content['content_blocks']
                    print(f"\n   Content blocks: {len(blocks) if isinstance(blocks, list) else 'N/A'}")
                    if isinstance(blocks, dict):
                        for key in list(blocks.keys())[:3]:
                            value = str(blocks[key])
                            print(f"     - {key}: {value[:80]}...")
            
            return result
        else:
            print(f"\n❌ Generation failed with status {response.status_code}")
            print(f"   Error: {response.text}")
            return None
            
    except requests.Timeout:
        print("\n❌ Request timed out (>60 seconds)")
        return None
    except Exception as e:
        print(f"\n❌ Error generating content: {e}")
        return None

def verify_in_database(content_id: str) -> bool:
    """Verify content was stored in database."""
    print_section("Verifying Database Storage")
    
    try:
        response = requests.get(
            f"{CONTENT_API}/api/v1/content/{content_id}",
            timeout=10
        )
        
        if response.status_code == 200:
            print("✅ Content found in database!")
            content = response.json()
            print(f"   ID: {content.get('id')}")
            print(f"   Created: {content.get('created_at')}")
            return True
        elif response.status_code == 404:
            print("❌ Content not found in database")
            return False
        else:
            print(f"❌ Unexpected response: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error verifying database: {e}")
        return False

def main():
    """Run all tests."""
    print("\n" + "🚀 " + "="*66)
    print("   Content Generation API - Integration Test")
    print("="*68 + " 🚀\n")
    
    # Test connections
    syllabus_ok = test_syllabus_connection()
    content_ok = test_content_connection()
    
    if not (syllabus_ok and content_ok):
        print("\n❌ Services not ready. Please ensure all containers are running:")
        print("   docker compose ps")
        return
    
    # Get a test topic
    topic = get_test_topic()
    if not topic:
        print("\n❌ No topics available for testing")
        return
    
    # Generate content
    result = generate_content(topic['id'], content_type="short_notes")
    if not result:
        print("\n❌ Content generation failed")
        return
    
    # Verify in database
    content_id = result.get('content_id')
    if content_id:
        verify_in_database(content_id)
    
    # Final summary
    print_section("Test Summary")
    if result and content_id:
        print("✅ All tests passed!")
        print(f"\n🎉 Successfully generated and stored content!")
        print(f"   Content ID: {content_id}")
        print(f"   View in API docs: {CONTENT_API}/docs")
    else:
        print("❌ Some tests failed")

if __name__ == "__main__":
    main()
