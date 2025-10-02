# upload image and chat

import requests
import json
import os
import time
import datetime
import mimetypes
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


def validate_api_key():
    """Validate that the API key is available"""
    API_KEY = os.getenv("AMPLIFY_API_KEY")
    if not API_KEY:
        print("Error: AMPLIFY_API_KEY not found in environment variables")
        print("Please set your API key in a .env file or environment variable")
        return None
    return API_KEY


def get_headers():
    """Get headers for API requests"""
    API_KEY = validate_api_key()
    if not API_KEY:
        return None

    return {"Content-Type": "application/json", "Authorization": f"Bearer {API_KEY}"}


def query_files():
    """
    Query files already uploaded to Amplify

    Returns:
        dict: Response containing file information or None if error
    """
    headers = get_headers()
    if not headers:
        return None

    base_url = "https://prod-api.vanderbilt.ai"
    query_url = f"{base_url}/files/query"

    payload = {
        "data": {
            "startDate": f"{(datetime.datetime.now() - datetime.timedelta(days=1)).strftime('%Y-%m-%dT00:00:00Z')}",
            "pageSize": 10,
            "pageIndex": 0,
            "forwardScan": True,
            "sortIndex": "createdAt",
            "types": ["text/plain", "image/png", "image/jpeg", "image/jpg"],
            # Other file type options:
            # "text/plain" - Plain text files
            # "application/json" - JSON files
            # "application/xml" - XML files
            # "text/html" - HTML files
            # "image/jpeg" - JPEG images
            # "image/png" - PNG images
            # "application/pdf" - PDF files
            "tags": [],
        }
    }

    try:
        response = requests.post(query_url, json=payload, headers=headers, timeout=30)

        if response.status_code == 200:
            files_info = response.json()
            return files_info
        elif response.status_code == 401:
            print("Error: Unauthorized - Check your API key")
            return None
        elif response.status_code == 403:
            print("Error: Forbidden - API key may be invalid or expired")
            return None
        elif response.status_code >= 500:
            print(
                f"Error: Server error (HTTP {response.status_code}) - Please try again later"
            )
            return None
        else:
            print(f"Error: Request failed with status code {response.status_code}")
            print(f"Response: {response.text}")
            return None

    except requests.exceptions.Timeout:
        print(
            "Error: Request timed out - Please check your internet connection and try again"
        )
        return None
    except requests.exceptions.ConnectionError:
        print("Error: Connection failed - Please check your internet connection")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error: Request failed - {e}")
        return None
    except Exception as e:
        print(f"Error: Unexpected error occurred - {e}")
        return None


def upload_file_to_amplify(
    file_path,
    knowledge_base="default",
    tags=None,
    actions=None,
    rag_on=False,
    group_id=None,
):
    """
    Upload a file to Amplify using the files/upload endpoint.

    Args:
        file_path (str): Path to the file to upload
        knowledge_base (str): Knowledge base to associate with the file (default: "default")
        tags (list): List of tags for the file (default: None)
        actions (list): List of actions to perform on the file (default: None)
        rag_on (bool): Whether to enable RAG processing (default: False)
        group_id (str): Group ID if applicable (default: None)

    Returns:
        dict: Response from the upload endpoint or None if error
    """
    headers = get_headers()
    if not headers:
        return None

    # Validate file exists
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}")
        return None

    base_url = "https://prod-api.vanderbilt.ai"
    upload_url = f"{base_url}/files/upload"

    file_name = os.path.basename(file_path)

    # Determine MIME type based on file extension
    mime_type, _ = mimetypes.guess_type(file_path)
    if mime_type is None:
        mime_type = "text/plain"

    # Set default tags if none provided
    if tags is None:
        tags = []

    # Set default actions if none provided
    if actions is None:
        actions = [
            {"name": "saveAsData"},
            {"name": "createChunks"},
            {"name": "ingestRag"},
            {"name": "makeDownloadable"},
            {"name": "extractText"},
        ]

    payload = {
        "data": {
            "type": mime_type,
            "name": file_name,
            "knowledgeBase": knowledge_base,
            "tags": tags,
            "data": {},
            "actions": actions,
            "ragOn": rag_on,
        }
    }

    # Add groupId if provided
    if group_id is not None:
        payload["data"]["groupId"] = group_id

    try:
        # Step 1: Get presigned URL
        response = requests.post(upload_url, json=payload, headers=headers, timeout=30)

        if response.status_code != 200:
            if response.status_code == 401:
                print("Error: Unauthorized - Check your API key")
                return None
            elif response.status_code == 403:
                print("Error: Forbidden - API key may be invalid or expired")
                return None
            elif response.status_code >= 500:
                print(
                    f"Error: Server error (HTTP {response.status_code}) - Please try again later"
                )
                return None
            else:
                print(
                    f"Error: Upload request failed with status code {response.status_code}"
                )
                print(f"Response: {response.text}")
                return None

        upload_response = response.json()

        if not upload_response.get("success"):
            print(
                f"Error: Upload failed - {upload_response.get('error', 'Unknown error')}"
            )
            return None

        # Step 2: Upload file to S3 using presigned URL
        presigned_url = upload_response.get("uploadUrl")
        if not presigned_url:
            print("Error: No upload URL received from server")
            return None

        # Read the file content
        try:
            with open(file_path, "rb") as file:
                file_content = file.read()
        except IOError as e:
            print(f"Error: Cannot read file {file_path}: {e}")
            return None

        # Upload to S3 using PUT request
        s3_headers = {"Content-Type": mime_type}
        s3_response = requests.put(
            presigned_url, data=file_content, headers=s3_headers, timeout=60
        )

        if s3_response.status_code != 200:
            print(f"Error: S3 upload failed with status {s3_response.status_code}")
            print(f"S3 Response: {s3_response.text}")
            return None

        print(f"✅ File uploaded successfully: {file_name}")
        return upload_response

    except requests.exceptions.Timeout:
        print(
            "Error: Request timed out - Please check your internet connection and try again"
        )
        return None
    except requests.exceptions.ConnectionError:
        print("Error: Connection failed - Please check your internet connection")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error: Request failed - {e}")
        return None
    except Exception as e:
        print(f"Error: Unexpected error occurred - {e}")
        return None


def chat_with_amplify(
    assistant_id,
    model,
    temperature,
    max_tokens,
    data_source_id,
    message,
    system_message=None,
):
    """
    Chat with Amplify using uploaded files or assistants

    Args:
        assistant_id (str): Assistant ID (optional)
        model (str): Model to use for chat
        temperature (float): Temperature for response generation
        max_tokens (int): Maximum tokens for response
        data_source_id (str): File ID to use as data source (optional)
        message (str): User message
        system_message (str): System message (optional)

    Returns:
        dict: Chat response or None if error
    """
    headers = get_headers()
    if not headers:
        return None

    base_url = "https://prod-api.vanderbilt.ai"
    chat_url = f"{base_url}/chat"

    # Build messages array
    messages = []
    if system_message:
        messages.append({"role": "system", "content": system_message})
    messages.append({"role": "user", "content": message})

    payload = {
        "data": {
            "temperature": temperature,
            "max_tokens": max_tokens,
            "messages": messages,
            "dataSources": [],
            "options": {
                "ragOnly": False,
                "skipRag": True,
                "model": {"id": model},
                "prompt": message,
            },
        }
    }

    # Add data source if provided
    if data_source_id is not None:
        payload["data"]["dataSources"] = [data_source_id]

    # Only add assistantId if it's provided
    if assistant_id is not None:
        payload["data"]["options"]["assistantId"] = assistant_id

    try:
        response = requests.post(chat_url, json=payload, headers=headers, timeout=30)

        if response.status_code == 200:
            return response.json()
        elif response.status_code == 401:
            print("Error: Unauthorized - Check your API key")
            return None
        elif response.status_code == 403:
            print("Error: Forbidden - API key may be invalid or expired")
            return None
        elif response.status_code == 404:
            print(
                "Error: Assistant or file not found - Check your assistant ID or file ID"
            )
            return None
        elif response.status_code == 429:
            print(
                "Error: Rate limit exceeded - Please wait before making another request"
            )
            return None
        elif response.status_code >= 500:
            print(
                f"Error: Server error (HTTP {response.status_code}) - Please try again later"
            )
            return None
        else:
            print(f"Error: Chat request failed with status code {response.status_code}")
            print(f"Response: {response.text}")
            return None

    except requests.exceptions.Timeout:
        print(
            "Error: Request timed out - Please check your internet connection and try again"
        )
        return None
    except requests.exceptions.ConnectionError:
        print("Error: Connection failed - Please check your internet connection")
        return None
    except requests.exceptions.RequestException as e:
        print(f"Error: Request failed - {e}")
        return None
    except Exception as e:
        print(f"Error: Unexpected error occurred - {e}")
        return None


def wait_for_file_processing(file_name, max_attempts=30, wait_seconds=10):
    """
    Wait for a file to be processed and available for use

    Args:
        file_name (str): Name of the file to wait for
        max_attempts (int): Maximum number of attempts to check
        wait_seconds (int): Seconds to wait between attempts

    Returns:
        str: File ID if found, None otherwise
    """
    print(f"Waiting for file '{file_name}' to be processed...")

    for attempt in range(1, max_attempts + 1):
        print(f"   Attempt {attempt}/{max_attempts} - Checking if file is available...")

        files_response = query_files()
        if not files_response:
            print("   Error: Could not query files")
            time.sleep(wait_seconds)
            continue

        files_list = files_response.get("data", {}).get("items", [])

        for file_info in files_list:
            if file_info.get("name") == file_name:
                file_id = file_info.get("id")
                print(f"✅ File is now available for use!")
                print(f"   File ID: {file_id}")
                return file_id

        if attempt < max_attempts:
            print(f"   File not ready yet. Waiting {wait_seconds} seconds...")
            time.sleep(wait_seconds)

    print("❌ File did not become available within the expected time")
    return None


def upload_and_analyze_medical_image(
    image_file_path, system_message=None, output_json_path=None
):
    """
    Upload an image file and get medical image analysis in JSON format

    Args:
        image_file_path (str): Path to the image file to upload (supports jpg, jpeg, png)
        system_message (str): Custom system message for medical analysis
        output_json_path (str): Path to save the JSON analysis output

    Returns:
        dict: Analysis results and file information or None if error
    """
    if not os.path.exists(image_file_path):
        print(f"Error: Image file not found: {image_file_path}")
        return None

    # Validate file extension
    file_extension = os.path.splitext(image_file_path)[1].lower()
    supported_extensions = [".jpg", ".jpeg", ".png"]
    if file_extension not in supported_extensions:
        print(
            f"Error: Unsupported file type. Supported types: {', '.join(supported_extensions)}"
        )
        return None

    print(f"=== Medical Image Analysis Pipeline ===")
    print(f"Uploading image file: {image_file_path}")

    # Step 1: Upload the image file
    upload_result = upload_file_to_amplify(
        file_path=image_file_path,
        knowledge_base="medical_analysis",
        tags=[
            "medical",
            "image",
            "analysis",
            file_extension[1:],
        ],  # Remove the dot from extension
        rag_on=True,
    )

    if not upload_result:
        print("❌ Image upload failed!")
        return None

    print("✅ Image file uploaded successfully!")

    # Step 2: Wait for file to be processed and available
    file_id = wait_for_file_processing(os.path.basename(image_file_path))
    if not file_id:
        return None

    # Step 3: Perform medical image analysis via chat
    print("\nPerforming medical image analysis...")

    # Default system message for medical analysis
    if system_message is None:
        system_message = """You are a medical image analysis assistant. 
Analyze the provided medical image and return your findings in a structured JSON format.
Include the following fields in your JSON response:
- image_type: Type of medical image (X-ray, MRI, CT, ultrasound, etc.)
- anatomical_region: Body part or region shown
- findings: List of observed medical findings
- abnormalities: Any detected abnormalities or concerns
- confidence_level: Your confidence in the analysis (high/medium/low)
- recommendations: Suggested next steps or follow-up actions
- technical_details: Image quality, artifacts, or technical observations

IMPORTANT: Respond with ONLY valid JSON format. Do not include any markdown formatting, code blocks, or additional text. Return pure JSON only."""

    # Analysis prompt
    analysis_prompt = """Please analyze this medical image and provide a detailed assessment in JSON format. 
Focus on identifying any medical findings, abnormalities, and providing clinical insights.
Return ONLY valid JSON - no markdown formatting or additional text."""

    # Wait additional time for file to be fully processed
    print("Waiting additional time for file processing...")
    time.sleep(30)

    # Perform the analysis
    analysis_result = chat_with_amplify(
        assistant_id=None,
        model="gpt-4o",
        temperature=0.3,
        max_tokens=1000,
        data_source_id=file_id,
        message=analysis_prompt,
        system_message=system_message,
    )

    if not analysis_result:
        print("❌ Medical analysis failed!")
        return None

    print("✅ Medical analysis completed!")

    # Step 4: Extract and format the medical analysis JSON
    if output_json_path is None:
        output_json_path = f"medical_analysis_{os.path.splitext(os.path.basename(image_file_path))[0]}.json"

    try:
        # Extract the actual JSON content from the AI response
        ai_response = analysis_result.get("data", "")

        # Try to extract JSON from markdown code blocks if present
        if "```json" in ai_response:
            # Extract content between ```json and ```
            start_marker = "```json"
            end_marker = "```"
            start_idx = ai_response.find(start_marker) + len(start_marker)
            end_idx = ai_response.find(end_marker, start_idx)
            if end_idx != -1:
                json_content = ai_response[start_idx:end_idx].strip()
            else:
                json_content = ai_response
        else:
            json_content = ai_response

        # Try to parse the extracted JSON
        try:
            medical_analysis = json.loads(json_content)
        except json.JSONDecodeError:
            # If parsing fails, save the raw response
            medical_analysis = {
                "raw_response": ai_response,
                "parse_error": "Could not parse JSON from AI response",
            }

        # Create a comprehensive output structure
        output_data = {
            "metadata": {
                "timestamp": datetime.datetime.now().isoformat(),
                "image_file": image_file_path,
                "analysis_type": "medical_image_analysis",
                "model_used": "gpt-4o",
            },
            "medical_analysis": medical_analysis,
            "original_response": analysis_result,
        }

        # Save the formatted output
        with open(output_json_path, "w") as f:
            json.dump(output_data, f, indent=2)
        print(f"✅ Analysis saved to: {output_json_path}")

        # Also print a summary to console
        if isinstance(medical_analysis, dict) and "image_type" in medical_analysis:
            print(f"\n📋 Analysis Summary:")
            print(f"   Image Type: {medical_analysis.get('image_type', 'Unknown')}")
            print(
                f"   Anatomical Region: {medical_analysis.get('anatomical_region', 'Unknown')}"
            )
            print(
                f"   Confidence Level: {medical_analysis.get('confidence_level', 'Unknown')}"
            )
            if medical_analysis.get("findings"):
                print(
                    f"   Key Findings: {len(medical_analysis['findings'])} items identified"
                )
            if medical_analysis.get("abnormalities"):
                print(
                    f"   Abnormalities: {len(medical_analysis['abnormalities'])} items noted"
                )

    except IOError as e:
        print(f"❌ Error saving JSON file: {e}")
        return None

    return {
        "upload_result": upload_result,
        "analysis_result": analysis_result,
        "json_file_path": output_json_path,
    }


if __name__ == "__main__":
    try:
        print("=== Medical Image Analysis Mode ===")
        print()

        # Use the sample medical image file
        image_file_path = "samples/sample_medical_image.jpg"

        if not os.path.exists(image_file_path):
            print(f"❌ Sample image file not found: {image_file_path}")
            print(
                "Please ensure the sample_medical_image.jpg file exists in the samples directory and that you are executing the script from the root directory."
            )
            sys.exit(1)

        print(f"Using sample image file: {image_file_path}")

        # Custom system message for medical analysis
        custom_system_message = """You are an expert medical image analysis assistant specializing in radiology and diagnostic imaging.
Analyze the provided medical image with clinical precision and return your findings in a structured JSON format.

Your analysis should include:
- image_type: Type of medical image (X-ray, MRI, CT, ultrasound, etc.)
- anatomical_region: Specific body part or region shown
- findings: Detailed list of observed medical findings and normal structures
- abnormalities: Any detected abnormalities, lesions, or concerning features
- confidence_level: Your confidence in the analysis (high/medium/low)
- recommendations: Suggested next steps, follow-up imaging, or clinical actions
- technical_details: Image quality assessment, artifacts, or technical observations
- differential_diagnosis: Possible diagnoses based on findings

IMPORTANT: Respond with ONLY valid JSON format. Do not include any markdown formatting, code blocks, or additional text. Return pure JSON only. Be thorough but concise in your analysis."""

        # Generate timestamped filename
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        output_filename = f"medical_analysis_results_{timestamp}.json"

        # Run the image analysis
        result = upload_and_analyze_medical_image(
            image_file_path=image_file_path,
            system_message=custom_system_message,
            output_json_path=output_filename,
        )

        if result:
            print("\n=== Medical Analysis Complete ===")
            print(f"✅ Analysis saved to: {result['json_file_path']}")
        else:
            print("\n❌ Medical analysis failed!")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"Unexpected error in main execution: {e}")
        sys.exit(1)
