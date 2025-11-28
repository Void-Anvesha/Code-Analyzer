"""
Code Analyzer with Gemini AI
Analyzes your codebase to find and fix errors
"""

import os
import re
import sys
from pathlib import Path
from typing import Optional
import google.generativeai as genai

# Configuration
CONFIG = {
    "max_file_size": 100000,
    "ignored_dirs": {
        "node_modules", ".git", "dist", "build", ".next", "venv",
        "__pycache__", ".venv", "env", ".env", "coverage", ".cache",
        ".idea", ".vscode", "target", "bin", "obj"
    },
    "ignored_files": {
        "package-lock.json", "yarn.lock", ".DS_Store",
        "pnpm-lock.yaml", "poetry.lock", "Pipfile.lock"
    },
    "supported_extensions": {
        ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rs",
        ".cpp", ".c", ".h", ".hpp", ".css", ".scss", ".html", ".json",
        ".yaml", ".yml", ".md", ".sql", ".rb", ".php", ".vue", ".svelte"
    }
}


def load_project_files(project_path: str) -> list[dict]:
    """Recursively load all supported files from the project."""
    print("\n📂 Scanning project files...")
    
    project_files = []
    root_path = Path(project_path).resolve()
    
    for file_path in root_path.rglob("*"):
        if file_path.is_dir():
            continue
        if any(ignored in file_path.parts for ignored in CONFIG["ignored_dirs"]):
            continue
        if file_path.name in CONFIG["ignored_files"]:
            continue
        if file_path.suffix not in CONFIG["supported_extensions"]:
            continue
        
        try:
            size = file_path.stat().st_size
            if size > CONFIG["max_file_size"]:
                continue
            
            content = file_path.read_text(encoding="utf-8", errors="ignore")
            relative_path = file_path.relative_to(root_path)
            
            project_files.append({
                "path": str(relative_path),
                "content": content,
                "size": size,
                "extension": file_path.suffix
            })
        except Exception as e:
            print(f"  ⚠️ Could not read: {file_path}")
    
    print(f"✅ Loaded {len(project_files)} files")
    return project_files


def extract_imports(content: str, extension: str) -> list[str]:
    """Extract import statements from file content."""
    imports = []
    
    if extension in {".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte"}:
        patterns = [
            r'import\s+.*?\s+from\s+[\'"](.+?)[\'"]',
            r'import\s+[\'"](.+?)[\'"]',
            r'require\s*\(\s*[\'"](.+?)[\'"]\s*\)',
        ]
        for pattern in patterns:
            imports.extend(re.findall(pattern, content))
    
    elif extension == ".py":
        patterns = [r'from\s+(\S+)\s+import', r'import\s+(\S+)']
        for pattern in patterns:
            imports.extend(re.findall(pattern, content))
    
    return imports


def analyze_dependencies(files: list[dict]) -> dict:
    """Build a dependency map for all files."""
    print("\n🔗 Analyzing dependencies...")
    
    dep_map = {}
    for file in files:
        imports = extract_imports(file["content"], file["extension"])
        dep_map[file["path"]] = {"imports": imports, "imported_by": []}
    
    file_paths = {f["path"] for f in files}
    for file_path, data in dep_map.items():
        for imp in data["imports"]:
            for candidate in file_paths:
                if imp in candidate or candidate.endswith(imp.replace(".", "/")):
                    dep_map[candidate]["imported_by"].append(file_path)
                    break
    
    return dep_map


def analyze_with_gemini(
    files: list[dict],
    dep_map: dict,
    error_message: Optional[str] = None
) -> str:
    """Send the codebase to Gemini for analysis."""
    print("\n🤖 Analyzing with Gemini AI...")
    print("   (This may take 10-30 seconds depending on project size)\n")
    
    file_list = "\n".join(f"- {f['path']} ({f['size']} bytes)" for f in files)
    
    file_contents = []
    total_chars = 0
    max_chars = 400000
    
    for f in files:
        section = f"\n\n===== FILE: {f['path']} =====\n{f['content']}"
        if total_chars + len(section) > max_chars:
            file_contents.append(f"\n\n===== FILE: {f['path']} =====\n[Truncated]")
        else:
            file_contents.append(section)
            total_chars += len(section)
    
    dep_info = []
    for path, data in dep_map.items():
        imports = f"imports: {', '.join(data['imports'][:5])}" if data['imports'] else "no imports"
        dep_info.append(f"  {path}: {imports}")
    
    prompt = f"""You are an expert code analyzer. Analyze this project thoroughly.

## PROJECT FILES:
{file_list}

## DEPENDENCY GRAPH:
{chr(10).join(dep_info)}

## SOURCE CODE:
{''.join(file_contents)}

{f"## USER QUESTION/ERROR:{chr(10)}{error_message}" if error_message else "## TASK: Find any bugs, issues, or improvements needed."}

## YOUR TASK:
1. Find ALL errors: syntax errors, bugs, logic issues
2. Locate precisely: specify exact file path and line numbers
3. Explain the problem clearly
4. Provide the CORRECTED code
5. Check for missing imports or dependency issues
6. Suggest improvements

Format clearly with file paths and code blocks."""

    try:
        model = genai.GenerativeModel("gemini-2.0-flash")
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"❌ Gemini API Error: {e}"


def get_simple_input(prompt_text: str) -> str:
    """Simple single-line input."""
    return input(prompt_text).strip()


def print_banner():
    print("\n" + "=" * 55)
    print("🔍  CODE ANALYZER WITH GEMINI AI")
    print("=" * 55)
    print("Analyze your entire codebase to find and fix errors")
    print("-" * 55)


def main():
    print_banner()
    
    # Check for API key
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("\n❌ GEMINI_API_KEY environment variable not set!")
        print("\nSet it with:")
        print("  $env:GEMINI_API_KEY='your_api_key_here'")
        print("\nGet your API key at: https://aistudio.google.com/apikey")
        sys.exit(1)
    
    genai.configure(api_key=api_key)
    
    # Get project path
    project_path = get_simple_input("\n📁 Enter project folder path (or . for current): ") or "."
    
    if not os.path.exists(project_path):
        print(f"❌ Path does not exist: {project_path}")
        sys.exit(1)
    
    abs_path = os.path.abspath(project_path)
    print(f"\n📍 Analyzing: {abs_path}")
    
    # Load files
    files = load_project_files(abs_path)
    
    if not files:
        print("❌ No supported files found in the project.")
        sys.exit(1)
    
    # Analyze dependencies
    dep_map = analyze_dependencies(files)
    
    # Get error/question - SIMPLE SINGLE LINE INPUT
    print("\n📋 Enter your error message or question (or press Enter to auto-analyze):")
    error_message = get_simple_input("   > ")
    
    # Analyze with Gemini
    analysis = analyze_with_gemini(files, dep_map, error_message if error_message else None)
    
    # Display results
    print("\n" + "=" * 55)
    print("📊 ANALYSIS RESULTS")
    print("=" * 55 + "\n")
    print(analysis)
    
    # Simple menu loop
    while True:
        print("\n" + "-" * 40)
        print("Options: [1] New question  [2] New project  [3] Exit")
        choice = get_simple_input("Choice: ")
        
        if choice == "1":
            new_question = get_simple_input("\n❓ Enter your question: ")
            if new_question:
                analysis = analyze_with_gemini(files, dep_map, new_question)
                print("\n📊 RESPONSE:\n")
                print(analysis)
        elif choice == "2":
            main()
            return
        else:
            print("\n👋 Goodbye!\n")
            break


if __name__ == "__main__":
    main()