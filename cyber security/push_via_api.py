import os
from github import Github, InputGitTreeElement
import base64

# Configuration
TOKEN = "YOUR_TOKEN_HERE" # User will provide this
REPO_NAME = "2401600047mca-oss/secure-medical-image"
BRANCH = "main"

def push_to_github():
    if TOKEN == "YOUR_TOKEN_HERE":
        print("Please provide a valid GitHub Token.")
        return

    g = Github(TOKEN)
    repo = g.get_repo(REPO_NAME)
    
    # Get the latest commit of the main branch
    try:
        master_ref = repo.get_git_ref(f"heads/{BRANCH}")
        master_sha = master_ref.object.sha
        base_tree = repo.get_git_tree(master_sha)
    except:
        # If repo is empty/branch doesn't exist
        master_sha = None
        base_tree = None

    element_list = list()
    
    # Files to ignore (same as .gitignore)
    ignore_list = [
        '__pycache__', '.env', 'instance', 'database.db', 'uploads', 
        '.vscode', '.pyre_configuration', 'github_uploader.py', 'push_via_api.py'
    ]

    for root, dirs, files in os.walk("."):
        # Remove ignored directories
        dirs[:] = [d for d in dirs if d not in ignore_list and not d.startswith('.')]
        
        for file in files:
            if file in ignore_list or file.startswith('.') or file.endswith('.pyc') or file.endswith('.bin'):
                continue
                
            file_path = os.path.join(root, file)
            # Remove leading './' or similar for GitHub path
            relative_path = os.path.relpath(file_path, ".").replace("\\", "/")
            
            with open(file_path, "rb") as f:
                content = f.read()
                
            # Create blob
            try:
                # Use base64 for binary files or large text files to be safe
                blob = repo.create_git_blob(base64.b64encode(content).decode("utf-8"), "base64")
                element = InputGitTreeElement(path=relative_path, mode='100644', type='blob', sha=blob.sha)
                element_list.append(element)
                print(f"Prepared: {relative_path}")
            except Exception as e:
                print(f"Error preparing {relative_path}: {e}")

    if not element_list:
        print("No files to upload.")
        return

    # Create tree
    if base_tree:
        tree = repo.create_git_tree(element_list, base_tree)
    else:
        tree = repo.create_git_tree(element_list)
        
    # Create commit
    parent = [repo.get_git_commit(master_sha)] if master_sha else []
    commit = repo.create_git_commit("Finalize Project: Secure Medical Image Protocol", tree, parent)
    
    # Update ref
    if master_sha:
        master_ref.edit(commit.sha)
    else:
        repo.create_git_ref(f"refs/heads/{BRANCH}", commit.sha)
        
    print(f"\n--- SUCCESS ---")
    print(f"Project pushed to {REPO_NAME} on branch '{BRANCH}'")

if __name__ == "__main__":
    push_to_github()
