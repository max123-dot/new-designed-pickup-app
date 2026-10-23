
import os
import re

def update_viewports():
    templates_dir = r'c:\Users\user\OneDrive\Documents\new designed pickup app\templates'
    pattern = re.compile(r'<meta name="viewport" content="width=1280">', re.IGNORECASE)
    replacement = '<meta name="viewport" content="width=device-width, initial-scale=1.0">'

    for root, dirs, files in os.walk(templates_dir):
        for file in files:
            if file.endswith('.html'):
                path = os.path.join(root, file)
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if pattern.search(content):
                    new_content = pattern.sub(replacement, content)
                    with open(path, 'w', encoding='utf-8') as f:
                        f.write(new_content)
                    print(f"Updated {path}")

if __name__ == "__main__":
    update_viewports()
