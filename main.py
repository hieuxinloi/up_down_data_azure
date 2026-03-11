import argparse
import os
import sys
from dotenv import load_dotenv

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from azure_client import AzureBlobManager
from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError

def select_or_create_container(manager: AzureBlobManager) -> str:
    containers = manager.list_containers()
    
    print("\nAvailable Containers:")
    if not containers:
        print("  (No containers found)")
    else:
        for idx, container in enumerate(containers, start=1):
            print(f"  {idx}. {container}")
            
    create_idx = len(containers) + 1
    print(f"  {create_idx}. [Create new container]")
    
    while True:
        try:
            choice = input("\nSelect a container by number (or type 'q' to quit): ").strip()
            if choice.lower() == 'q':
                sys.exit(0)
                
            choice_idx = int(choice)
            if 1 <= choice_idx <= len(containers):
                return containers[choice_idx - 1]
            elif choice_idx == create_idx:
                new_name = input("Enter name for the new container: ").strip()
                if not new_name:
                    print("Container name cannot be empty.")
                    continue
                if manager.create_container(new_name):
                    return new_name
            else:
                print("Invalid choice. Please try again.")
        except ValueError:
            print("Please enter a valid number.")

def interactive_blob_selection(manager: AzureBlobManager, container_name: str, initial_prefix: str = ""):
    blobs = manager.list_blobs(container_name)
    if not blobs:
        print("No blobs found in this container.")
        sys.exit(0)
        
    n2_folders = set()
    for blob in blobs:
        parts = blob.split('/')
        if len(parts) >= 3:
            n2_path = "/".join(parts[:-2]) + "/"
            n2_folders.add(n2_path)
    n2_folders = sorted(list(n2_folders))
    
    current_prefix = initial_prefix
    
    while True:
        current_level_folders = set()
        current_level_files = []
        
        for blob in blobs:
            if blob.startswith(current_prefix):
                remainder = blob[len(current_prefix):]
                if "/" in remainder:
                    folder_name = remainder.split("/")[0] + "/"
                    current_level_folders.add(folder_name)
                elif remainder: 
                    current_level_files.append(remainder)
                    
        current_level_folders = sorted(list(current_level_folders))
        current_level_files = sorted(current_level_files)
        
        print(f"\n--- Current Location: {container_name}/{current_prefix} ---")
        options = []
        
        if current_prefix != "":
            options.append(("[Go Up One Level]", "UP"))
            
        for n2 in n2_folders:
            if n2.startswith(current_prefix):
                remainder = n2[len(current_prefix):]
                if remainder.count('/') > 1:
                    options.append((f"[Quick Jump to] {n2}", ("DIR", n2)))
                    
        options.append(("[Download All in this folder]", "ALL"))
        
        for folder in current_level_folders:
            options.append((f"[Folder] {folder}", ("DIR", current_prefix + folder)))
            
        for file in current_level_files:
            options.append((f"[File] {file}", ("FILE", current_prefix + file)))
            
        for idx, (label, val) in enumerate(options, start=1):
            print(f"  {idx}. {label}")
            
        choice = input(f"\nSelect option(s) by number, space-separated for multiple (e.g., '3 5 7'), or 'q' to go back: ").strip()
        if choice.lower() == 'q':
            if current_prefix != "":
                parts = current_prefix.strip("/").split("/")
                if len(parts) <= 1:
                    current_prefix = ""
                else:
                    current_prefix = "/".join(parts[:-1]) + "/"
                continue
            else:
                return "BACK", ""
            
        try:
            choice_parts = choice.split()
            selected_files = []
            acted = False
            
            for part in choice_parts:
                choice_idx = int(part)
                if 1 <= choice_idx <= len(options):
                    selected_label, action = options[choice_idx - 1]
                    
                    if action == "UP":
                        parts = current_prefix.strip("/").split("/")
                        if len(parts) <= 1:
                            current_prefix = ""
                        else:
                            current_prefix = "/".join(parts[:-1]) + "/"
                        acted = True
                        break 
                    elif action == "ALL":
                        return "ALL", current_prefix
                    elif isinstance(action, tuple) and action[0] == "DIR":
                        current_prefix = action[1]
                        acted = True
                        break 
                    elif isinstance(action, tuple) and action[0] == "FILE":
                        selected_files.append(action[1])
                else:
                    print(f"Invalid choice '{part}'. Skipping.")
                    
            if selected_files:
                return "FILES", selected_files, current_prefix
            elif action == "ALL":
                pass 
        except ValueError:
            print("Please enter valid numbers.")

def main():
    parser = argparse.ArgumentParser(description="Azure Blob Storage Uploader/Downloader (Interactive)")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    upload_parser = subparsers.add_parser("upload", help="Upload a file to Azure Blob Storage")
    upload_parser.add_argument("local_path", nargs='?', help="Path to the local file to upload (optional, prompts if omitted)")

    download_parser = subparsers.add_parser("download", help="Download a blob from Azure Blob Storage")
    download_parser.add_argument("blob_name", nargs='?', help="Name of the blob to download (optional, prompts if omitted)")
    download_parser.add_argument("local_path", nargs='?', help="Local path to save the downloaded file (optional)")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    load_dotenv()
    connection_string = os.getenv("AZURE_CONNECTION_STRING")

    if not connection_string:
        print("Error: AZURE_CONNECTION_STRING must be set in .env file or environment variables.")
        sys.exit(1)

    try:
        manager = AzureBlobManager(connection_string)
    except Exception as e:
        print(f"Failed to initialize Azure Blob Manager: {e}")
        sys.exit(1)

    while True:
        container_name = select_or_create_container(manager)
        print(f"\n--- Using container: {container_name} ---\n")
    
        if args.command == "upload":
            local_path = args.local_path
            if not local_path:
                while True:
                    local_path = input("\nEnter path to the local file or directory to upload (or 'q' to go back): ").strip()
                    if local_path.lower() == 'q':
                        break
                    if not local_path:
                        print("Path cannot be empty.")
                        continue
                    if not os.path.exists(local_path):
                        print(f"Error: Path '{local_path}' does not exist.")
                        continue
                    break
                    
            if local_path.lower() == 'q':
                continue 
                
            folder_path = input("\nEnter destination folder path inside container (optional, press Enter to use root, or 'q' to go back): ").strip()
            if folder_path.lower() == 'q':
                continue
                
            filename = os.path.basename(local_path)
            
            if folder_path:

                folder_path = folder_path.strip("/")
                blob_name = f"{folder_path}/{filename}"
            else:
                blob_name = filename
                
            manager.upload_file(container_name, local_path, blob_name)
            sys.exit(0) 
    
        elif args.command == "download":
            blob_name = args.blob_name
            if not blob_name:
                current_path_state = ""
                while True:
                    result = interactive_blob_selection(manager, container_name, current_path_state)
                    
                    if result[0] == "BACK":
                        break 
                        
                    if result[0] == "FILES":
                        action, path_val, current_path_state = result
                    else:
                        action, path_val = result
                        current_path_state = path_val
                    
                    if action == "FILES":
                        local_path = args.local_path
                        is_multiple = len(path_val) > 1
                    
                        if not local_path:
                            if is_multiple:
                                local_path = input(f"\nEnter local directory to save {len(path_val)} files (press Enter for current dir, or 'q' to go back): ").strip()
                                if local_path.lower() == 'q':
                                    continue 
                                if not local_path:
                                    local_path = "."
                            else:
                                default_name = os.path.basename(path_val[0])
                                local_path = input(f"\nEnter local path to save (press Enter to save as '{default_name}', or 'q' to go back): ").strip()
                                if local_path.lower() == 'q':
                                    continue 
                                if not local_path:
                                    local_path = default_name
                                    
                        for p_val in path_val:
                            default_name = os.path.basename(p_val)
                            current_local_path = local_path
                            
                            if is_multiple or (os.path.exists(local_path) and os.path.isdir(local_path)) or not os.path.splitext(local_path)[1]:
                                current_local_path = os.path.join(local_path, default_name)
                                
                                os.makedirs(local_path, exist_ok=True)
                                
                            manager.download_file(container_name, p_val, current_local_path)
                        
                        sys.exit(0) 
                        
                    elif action == "ALL":
                        blobs = manager.list_blobs(container_name)
                        matching_blobs = [b for b in blobs if b.startswith(path_val)]
                        print(f"\nFound {len(matching_blobs)} files to download.")
                        
                        local_dir = args.local_path
                        if not local_dir:
                            local_dir = input(f"Enter local directory to save {len(matching_blobs)} files (press Enter for current dir, or 'q' to go back): ").strip()
                            if local_dir.lower() == 'q':
                                continue 
                            if not local_dir:
                                local_dir = "."
                                
                        os.makedirs(local_dir, exist_ok=True)
                                
                        for b in matching_blobs:
                            relative_name = b[len(path_val):]
                            if not relative_name:
                                relative_name = os.path.basename(b)
                            dest_path = os.path.join(local_dir, relative_name.replace("/", os.sep))
                            manager.download_file(container_name, b, dest_path)
                            
                        sys.exit(0) 
            else:
                local_path = args.local_path
                if not local_path:
                    local_path = os.path.basename(blob_name)
                manager.download_file(container_name, blob_name, local_path)
                sys.exit(0) 

if __name__ == "__main__":
    main()
