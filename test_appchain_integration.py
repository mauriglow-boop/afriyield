#!/usr/bin/env python3
"""
Test script for Initia Appchain integration
"""

import os
import sys
import django

# Add the backend directory to Python path
sys.path.insert(0, '/home/gemtec/My projects/afri/backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Setup Django
django.setup()

from app.services.initia_appchain import InitiaAppchainService

def test_appchain_connection():
    """Test connection to the Initia appchain"""
    print("🔗 Testing Initia Appchain Connection...")

    try:
        service = InitiaAppchainService()

        # Test network status
        print("📊 Getting network stats...")
        stats = service.get_network_stats()
        print(f"   Chain ID: {stats.get('chain_id')}")
        print(f"   Block Height: {stats.get('block_height')}")
        print(f"   Validators: {stats.get('validator_count')}")
        print(f"   Status: {stats.get('network_status')}")

        # Test validator address (from our genesis)
        validator_address = "init1vk6xesxujwxgkz58jm95nw5jlghawfxxhjpvpr"
        print(f"\n💰 Testing balance check for validator: {validator_address}")
        balance = service.get_balance(validator_address, 'uinit')
        if balance is not None:
            formatted_balance = service.format_amount(str(balance))
            print(f"   Balance: {formatted_balance} INIT")
        else:
            print("   Failed to get balance")

        # Test address validation
        print("\n✅ Testing address validation...")
        is_valid = service.validate_address(validator_address)
        print(f"   Address valid: {is_valid}")

        print("\n🎉 Appchain integration test completed successfully!")
        return True

    except Exception as e:
        print(f"❌ Test failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_appchain_connection()
    sys.exit(0 if success else 1)