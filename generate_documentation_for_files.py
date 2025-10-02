# generate documentatiuon for files

import requests
import json
import os
import time
import datetime
import mimetypes
import sys
import glob
from pathlib import Path
from typing import List, Dict, Any, Optional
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
            "types": [
                "text/plain",
                "text/x-python",
                "application/json",
                "text/xml",
                "text/html",
            ],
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
    knowledge_base="documentation",
    tags=None,
    actions=None,
    rag_on=False,
    group_id=None,
):
    """
    Upload a file to Amplify using the files/upload endpoint.

    Args:
        file_path (str): Path to the file to upload
        knowledge_base (str): Knowledge base to associate with the file (default: "documentation")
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


def get_supported_file_extensions():
    """
    Get list of supported file extensions for documentation generation.

    Returns:
        list: List of supported file extensions
    """
    return [
        ".py",  # Python
        ".js",  # JavaScript
        ".ts",  # TypeScript
        ".java",  # Java
        ".cpp",  # C++
        ".c",  # C
        ".cs",  # C#
        ".php",  # PHP
        ".rb",  # Ruby
        ".go",  # Go
        ".rs",  # Rust
        ".swift",  # Swift
        ".kt",  # Kotlin
        ".scala",  # Scala
        ".r",  # R
        ".m",  # MATLAB/Objective-C
        ".pl",  # Perl
        ".sh",  # Shell script
        ".sql",  # SQL
        ".html",  # HTML
        ".css",  # CSS
        ".xml",  # XML
        ".json",  # JSON
        ".yaml",  # YAML
        ".yml",  # YAML
        ".md",  # Markdown
        ".txt",  # Text
    ]


def scan_directory_for_source_files(directory_path: str) -> List[str]:
    """
    Scan a directory for source files that can be documented.

    Args:
        directory_path (str): Path to the directory to scan

    Returns:
        list: List of file paths to source files
    """
    if not os.path.exists(directory_path):
        print(f"Error: Directory not found: {directory_path}")
        return []

    if not os.path.isdir(directory_path):
        print(f"Error: Path is not a directory: {directory_path}")
        return []

    supported_extensions = get_supported_file_extensions()
    source_files = []

    print(f"Scanning directory: {directory_path}")
    print(f"Supported extensions: {', '.join(supported_extensions)}")

    # Walk through the directory recursively
    for root, dirs, files in os.walk(directory_path):
        # Skip common directories that shouldn't be documented
        dirs[:] = [
            d
            for d in dirs
            if d not in [".git", "__pycache__", "node_modules", ".venv", "venv", "env"]
        ]

        for file in files:
            file_path = os.path.join(root, file)
            file_ext = os.path.splitext(file)[1].lower()

            if file_ext in supported_extensions:
                source_files.append(file_path)
                print(f"  Found: {file_path}")

    print(f"Total source files found: {len(source_files)}")
    return source_files


def generate_documentation_for_file(
    file_path: str,
    system_message: Optional[str] = None,
    output_dir: str = "documentation",
    include_code_analysis: bool = True,
    include_usage_examples: bool = True,
    include_api_reference: bool = True,
) -> Optional[Dict[str, Any]]:
    """
    Generate comprehensive documentation for a single source file.

    Args:
        file_path (str): Path to the source file
        system_message (str): Custom system message for documentation generation
        output_dir (str): Directory to save documentation
        include_code_analysis (bool): Whether to include code analysis
        include_usage_examples (bool): Whether to include usage examples
        include_api_reference (bool): Whether to include API reference

    Returns:
        dict: Documentation results and file information or None if error
    """
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}")
        return None

    file_name = os.path.basename(file_path)
    file_ext = os.path.splitext(file_path)[1].lower()

    print(f"\n=== Generating Documentation for {file_name} ===")

    # Step 1: Upload the source file
    upload_result = upload_file_to_amplify(
        file_path=file_path,
        knowledge_base="code_documentation",
        tags=[
            "source_code",
            "documentation",
            file_ext[1:],  # Remove the dot from extension
            "code_analysis",
        ],
        rag_on=True,
    )

    if not upload_result:
        print("❌ File upload failed!")
        return None

    print("✅ Source file uploaded successfully!")

    # Step 2: Wait for file to be processed and available
    file_id = wait_for_file_processing(file_name)
    if not file_id:
        return None

    # Step 3: Generate documentation via chat
    print("\nGenerating documentation...")

    # Default system message for documentation generation
    if system_message is None:
        system_message = f"""You are an expert software documentation specialist. 
Analyze the provided source code file and generate comprehensive documentation in Markdown format.

The documentation should include:

1. **File Overview**: Brief description of what the file contains and its purpose
2. **Dependencies**: List of imports and external dependencies
3. **Classes and Functions**: Detailed documentation for each class and function including:
   - Purpose and functionality
   - Parameters and their types
   - Return values and types
   - Examples of usage
   - Any important notes or warnings
4. **Code Structure**: Overview of the code organization and architecture
5. **Usage Examples**: Practical examples showing how to use the code
6. **API Reference**: Complete API documentation if applicable

IMPORTANT: 
- Return ONLY valid Markdown format
- Be thorough but concise
- Include code examples where appropriate
- Use proper Markdown formatting (headers, code blocks, lists, etc.)
- Focus on clarity and usefulness for developers"""

    # Build the documentation prompt
    documentation_prompt = f"""Please analyze this {file_ext} source code file and generate comprehensive documentation.

Include the following sections:
1. File Overview and Purpose
2. Dependencies and Imports
3. Detailed documentation for all classes and functions
4. Code structure and organization
5. Usage examples and code snippets
6. API reference (if applicable)

Make the documentation clear, comprehensive, and developer-friendly. Include code examples where helpful."""

    # Wait additional time for file to be fully processed
    print("Waiting additional time for file processing...")
    time.sleep(30)

    # Generate the documentation
    documentation_result = chat_with_amplify(
        assistant_id=None,
        model="gpt-4o",
        temperature=0.3,
        max_tokens=2000,
        data_source_id=file_id,
        message=documentation_prompt,
        system_message=system_message,
    )

    if not documentation_result:
        print("❌ Documentation generation failed!")
        return None

    print("✅ Documentation generated successfully!")

    # Step 4: Save the documentation
    os.makedirs(output_dir, exist_ok=True)

    # Extract the documentation content
    doc_content = documentation_result.get("data", "")

    # Create the output filename
    base_name = os.path.splitext(file_name)[0]
    doc_filename = f"{base_name}_documentation.md"
    doc_file_path = os.path.join(output_dir, doc_filename)

    # Add metadata header to the documentation
    metadata_header = f"""# Documentation for {file_name}

**Generated on:** {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  
**Source File:** {file_path}  
**File Type:** {file_ext}  

---

"""

    # Combine metadata and documentation content
    full_documentation = metadata_header + doc_content

    try:
        with open(doc_file_path, "w", encoding="utf-8") as f:
            f.write(full_documentation)
        print(f"✅ Documentation saved to: {doc_file_path}")

    except IOError as e:
        print(f"❌ Error saving documentation file: {e}")
        return None

    return {
        "upload_result": upload_result,
        "documentation_result": documentation_result,
        "doc_file_path": doc_file_path,
        "file_name": file_name,
        "file_path": file_path,
    }


def generate_documentation_for_directory(
    directory_path: str,
    output_dir: str = "documentation",
    system_message: Optional[str] = None,
    max_files: Optional[int] = None,
    file_pattern: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Generate documentation for all source files in a directory.

    Args:
        directory_path (str): Path to the directory containing source files
        output_dir (str): Directory to save documentation
        system_message (str): Custom system message for documentation generation
        max_files (int): Maximum number of files to process (None for all)
        file_pattern (str): File pattern to match (e.g., "*.py" for Python files only)

    Returns:
        dict: Summary of documentation generation results
    """
    print(f"=== Documentation Generation Pipeline ===")
    print(f"Source directory: {directory_path}")
    print(f"Output directory: {output_dir}")

    # Scan for source files
    source_files = scan_directory_for_source_files(directory_path)

    if not source_files:
        print("❌ No source files found in the directory!")
        return {"success": False, "error": "No source files found"}

    # Apply file pattern filter if specified
    if file_pattern:
        import fnmatch

        filtered_files = []
        for file_path in source_files:
            if fnmatch.fnmatch(os.path.basename(file_path), file_pattern):
                filtered_files.append(file_path)
        source_files = filtered_files
        print(f"After pattern filtering ({file_pattern}): {len(source_files)} files")

    # Apply max files limit if specified
    if max_files and len(source_files) > max_files:
        source_files = source_files[:max_files]
        print(f"Limited to {max_files} files")

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)

    # Process each file
    results = []
    successful = 0
    failed = 0

    for i, file_path in enumerate(source_files, 1):
        print(f"\n--- Processing file {i}/{len(source_files)} ---")

        try:
            result = generate_documentation_for_file(
                file_path=file_path,
                system_message=system_message,
                output_dir=output_dir,
            )

            if result:
                results.append(result)
                successful += 1
                print(f"✅ Successfully documented: {os.path.basename(file_path)}")
            else:
                failed += 1
                print(f"❌ Failed to document: {os.path.basename(file_path)}")

        except Exception as e:
            failed += 1
            print(f"❌ Error processing {os.path.basename(file_path)}: {e}")

        # Add a small delay between files to avoid rate limiting
        if i < len(source_files):
            print("Waiting 5 seconds before next file...")
            time.sleep(5)

    # Generate summary report
    summary = {
        "success": True,
        "total_files": len(source_files),
        "successful": successful,
        "failed": failed,
        "output_directory": output_dir,
        "results": results,
        "timestamp": datetime.datetime.now().isoformat(),
    }

    # Save summary report
    summary_file_path = os.path.join(output_dir, "documentation_summary.json")
    try:
        with open(summary_file_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        print(f"\n✅ Summary report saved to: {summary_file_path}")
    except IOError as e:
        print(f"❌ Error saving summary report: {e}")

    # Print final summary
    print(f"\n=== Documentation Generation Complete ===")
    print(f"Total files processed: {len(source_files)}")
    print(f"Successfully documented: {successful}")
    print(f"Failed: {failed}")
    print(f"Documentation saved to: {output_dir}")

    return summary


if __name__ == "__main__":
    try:
        print("=== Source Code Documentation Generator ===")
        print()

        # Configuration
        source_directory = "samples/example_files"
        output_directory = "samples/generated_documentation"

        if not os.path.exists(source_directory):
            print(f"❌ Source directory not found: {source_directory}")
            print(
                "Please ensure the example_files directory exists and contains source files."
            )
            sys.exit(1)

        print(f"Using source directory: {source_directory}")
        print(f"Output will be saved to: {output_directory}")

        # Custom system message for documentation generation
        custom_system_message = """You are an expert software documentation specialist with deep knowledge of multiple programming languages and best practices for code documentation.

Your task is to analyze source code files and generate comprehensive, professional documentation in Markdown format.

For each source file, provide:

## File Overview
- Brief description of the file's purpose and functionality
- Main components and their roles
- Overall architecture and design patterns used

## Dependencies
- List of imports and external dependencies
- Version requirements if specified
- Purpose of each major dependency

## Classes and Functions Documentation
For each class:
- Class purpose and responsibilities
- Constructor parameters and their types
- Public methods with detailed descriptions
- Private methods if they're important for understanding
- Inheritance relationships if applicable

For each function:
- Purpose and functionality
- Parameters with types and descriptions
- Return values with types and descriptions
- Examples of usage
- Any side effects or important notes
- Exceptions that may be raised

## Code Structure
- Overview of how the code is organized
- Key design patterns used
- File structure and module organization

## Usage Examples
- Practical examples showing how to use the classes and functions
- Common use cases and patterns
- Integration examples if applicable

## API Reference
- Complete API documentation for public interfaces
- Parameter types and constraints
- Return value specifications
- Error handling information

## Best Practices and Notes
- Any important implementation details
- Performance considerations
- Security considerations if applicable
- Known limitations or caveats

IMPORTANT GUIDELINES:
- Use clear, concise language
- Include code examples where helpful
- Use proper Markdown formatting
- Be thorough but avoid redundancy
- Focus on developer usability
- Include type information where available
- Provide context for complex functionality"""

        # Generate documentation for all files in the directory
        result = generate_documentation_for_directory(
            directory_path=source_directory,
            output_dir=output_directory,
            system_message=custom_system_message,
            max_files=None,  # Process all files
            file_pattern="*.py",  # Focus on Python files for this example
        )

        if result and result.get("success"):
            print(f"\n=== Documentation Generation Complete ===")
            print(f"✅ Successfully documented {result['successful']} files")
            print(f"📁 Documentation saved to: {output_directory}")

            if result.get("failed", 0) > 0:
                print(f"⚠️  {result['failed']} files failed to document")
        else:
            print("\n❌ Documentation generation failed!")
            sys.exit(1)

    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"Unexpected error in main execution: {e}")
        sys.exit(1)
