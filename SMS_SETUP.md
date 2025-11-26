# SMS Configuration Guide

## Setup Instructions

### 1. Install Twilio Package
```powershell
uv add twilio
```

### 2. Get Twilio Credentials
1. Sign up for a free account at https://www.twilio.com/try-twilio
2. Get your credentials from the Twilio Console:
   - Account SID
   - Auth Token
   - Twilio Phone Number (you'll get one when you sign up)

### 3. Set Environment Variables

**Option A: Temporary (current session only)**
```powershell
$env:TWILIO_ACCOUNT_SID="your_account_sid_here"
$env:TWILIO_AUTH_TOKEN="your_auth_token_here"
$env:TWILIO_PHONE_NUMBER="+1234567890"
```

**Option B: Create a `.env` file (recommended)**
Create a file named `.env` in the project root:
```
TWILIO_ACCOUNT_SID=your_account_sid_here
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_PHONE_NUMBER=+1234567890
```

Then install python-dotenv and load it in app.py:
```powershell
uv add python-dotenv
```

**Option C: Windows Environment Variables (permanent)**
```powershell
[System.Environment]::SetEnvironmentVariable('TWILIO_ACCOUNT_SID', 'your_account_sid_here', 'User')
[System.Environment]::SetEnvironmentVariable('TWILIO_AUTH_TOKEN', 'your_auth_token_here', 'User')
[System.Environment]::SetEnvironmentVariable('TWILIO_PHONE_NUMBER', '+1234567890', 'User')
```

### 4. Phone Number Format
Make sure phone numbers are in E.164 format: `+[country code][number]`
Examples:
- Russia: +79123456789
- USA: +12125551234

### 5. Test SMS Feature
1. Run the application
2. Go to "Поиск по дате последнего обслуживания"
3. Search for clients
4. Click the "SMS" button next to a client
5. Edit the message and send

## Twilio Free Trial Limitations
- Can only send to verified phone numbers
- Messages include "Sent from your Twilio trial account"
- Limited number of free messages

## Alternative SMS Providers
If you prefer other services, you can modify the `/api/send-sms` endpoint to use:
- **Vonage (Nexmo)**: https://www.vonage.com/
- **MessageBird**: https://www.messagebird.com/
- **Plivo**: https://www.plivo.com/

## Troubleshooting
- Error "SMS service not configured": Environment variables not set
- Error "Twilio library not installed": Run `uv add twilio`
- SMS not received: Check phone number format and Twilio account status
