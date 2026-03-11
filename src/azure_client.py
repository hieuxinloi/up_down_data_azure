import os
from azure.storage.blob import BlobServiceClient
from azure.core.exceptions import ResourceExistsError, ResourceNotFoundError

class AzureBlobManager:
    def __init__(self, connection_string: str):
        self.blob_service_client = BlobServiceClient.from_connection_string(connection_string)

    def list_containers(self):
        """Lists all containers in the storage account."""
        try:
            return [container.name for container in self.blob_service_client.list_containers()]
        except Exception as e:
            print(f"Error listing containers: {e}")
            return []

    def create_container(self, container_name: str):
        """Creates a new container."""
        try:
            container_client = self.blob_service_client.get_container_client(container_name)
            container_client.create_container()
            print(f"Container '{container_name}' created successfully.")
            return True
        except ResourceExistsError as e:
            if getattr(e, 'error_code', None) == 'ContainerBeingDeleted':
                print(f"Container '{container_name}' limits are locked because it was recently deleted and Azure is still cleaning it up (can take several seconds or minutes). Please wait before recreating it.")
            else:
                print(f"Container '{container_name}' already exists.")
            return False
        except Exception as e:
            print(f"Error creating container '{container_name}': {e}")
            return False

    def list_blobs(self, container_name: str):
        """Lists all blobs in the specified container."""
        try:
            container_client = self.blob_service_client.get_container_client(container_name)
            blobs = container_client.list_blobs()
            return [blob.name for blob in blobs]
        except Exception as e:
            print(f"Error listing blobs in '{container_name}': {e}")
            return []

    def upload_file(self, container_name: str, local_file_path: str, dest_folder: str = ""):
        """Uploads a local file or directory to the specified Azure Blob Storage container."""
        if not os.path.exists(local_file_path):
            raise FileNotFoundError(f"Local file not found: {local_file_path}")
            
        container_client = self.blob_service_client.get_container_client(container_name)
            
        if os.path.isfile(local_file_path):
            filename = os.path.basename(local_file_path)
            blob_name = f"{dest_folder}/{filename}" if dest_folder else filename
            blob_name = blob_name.strip("/")
            
            blob_client = container_client.get_blob_client(blob_name)
            try:
                with open(local_file_path, "rb") as data:
                    blob_client.upload_blob(data, overwrite=True)
                print(f"Successfully uploaded {local_file_path} to container '{container_name}' as '{blob_name}'")
                return True
            except Exception as e:
                print(f"Failed to upload {local_file_path}: {e}")
                return False
                
        elif os.path.isdir(local_file_path):
            success_count = 0
            fail_count = 0
            base_dir_name = os.path.basename(os.path.abspath(local_file_path))
            
            cloud_root = f"{dest_folder}/{base_dir_name}" if dest_folder else base_dir_name
            cloud_root = cloud_root.strip("/")
            
            print(f"Uploading directory '{local_file_path}' into '{cloud_root}/'...")
            
            for root, _, files in os.walk(local_file_path):
                for file in files:
                    full_local_path = os.path.join(root, file)
                    relative_path = os.path.relpath(full_local_path, local_file_path)
                    
                    blob_name = f"{cloud_root}/{relative_path}".replace(os.path.sep, '/')
                    
                    blob_client = container_client.get_blob_client(blob_name)
                    try:
                        with open(full_local_path, "rb") as data:
                            blob_client.upload_blob(data, overwrite=True)
                        print(f"  -> Uploaded: {blob_name}")
                        success_count += 1
                    except Exception as e:
                        print(f"  -> Failed to upload {full_local_path}: {e}")
                        fail_count += 1
            
            print(f"Directory upload summary: {success_count} succeeded, {fail_count} failed.")
            return True

    def download_file(self, container_name: str, blob_name: str, download_file_path: str):
        """Downloads a blob from the specified Azure Blob Storage container to a local file."""
        container_client = self.blob_service_client.get_container_client(container_name)
        blob_client = container_client.get_blob_client(blob_name)
        
        try:
            download_dir = os.path.dirname(os.path.abspath(download_file_path))
            if download_dir:
                os.makedirs(download_dir, exist_ok=True)
            
            with open(download_file_path, "wb") as download_file:
                download_file.write(blob_client.download_blob().readall())
            print(f"Successfully downloaded blob '{blob_name}' from container '{container_name}' to '{download_file_path}'")
            return True
        except ResourceNotFoundError:
            print(f"Blob '{blob_name}' not found in container '{container_name}'.")
            return False
        except Exception as e:
            print(f"Failed to download blob '{blob_name}': {e}")
            return False
