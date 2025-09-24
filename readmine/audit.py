# Iterate through all the readme files in the "readmes" directory
# Split into "repo" and "project" at "_" and "extension" at "."
# Call the "check_remote_readme_exists" function in readmine.py
# Print the result and count statistics

import os
import re
from collections import defaultdict
from readmine import check_remote_readme_exists

# Initialize counters
# Initialize counters
def init_counters():
    return {
        'branch': defaultdict(int),
        'location': defaultdict(int),
        'case': defaultdict(int),
        'extension': defaultdict(int),
        'combination': defaultdict(int)
    }

counters = init_counters()

# Track files with and without READMEs
files_without_readme = []
total_files = 0
files_with_readme = 0

for filename in os.listdir("readmes"):
    # if 'erlo' not in filename:
    #     continue
    total_files += 1
    
    # First split on the last period to separate extension
    if '.' not in filename:
        print(f"Skipping file without extension: {filename}")
        continue
        
    # Split into base and extension
    base_name, extension = filename.rsplit('.', 1)

    if not base_name:
        continue
    
    # Now try splitting base_name on each _ to find username/reponame
    parts = base_name.split('_')
    found = False
    
    for i in range(1, len(parts)):
        username = '_'.join(parts[:i])
        reponame = '_'.join(parts[i:])
        if i != 1:
            print(f"  Trying split {i}: {username}/{reponame}")
        exists, branch, location, case, ext_found = check_remote_readme_exists(username, reponame, False)
        if exists:
            found = True
            break

    # Print the result
    if exists:
        files_with_readme += 1
        # Update counters
        counters['branch'][branch] += 1
        counters['location'][location] += 1
        counters['case'][case] += 1
        counters['extension'][ext_found] += 1
            
        # Create combination key
        combination = '\\'.join([branch, location, case, ext_found])
        counters['combination'][combination] += 1
        
        print(f"{filename}: exists at {location} (case: {case}), extension: {ext_found}, branch: {branch}")
    else:
        print(f"{filename}: does not exist")
        files_without_readme.append(filename)

    # Print statistics every 25 files
    if total_files % 25 == 0:
        print("\n" + "="*60)
        print(f"=== Progress Statistics (Files 1-{total_files}) ===")
        print("="*60)
        print(f"Files processed: {total_files}")
        print(f"Files with README: {files_with_readme} ({(files_with_readme/total_files*100):.1f}%)\n")
        
        # Print cumulative distribution
        print("Cumulative distribution:")
        for category in ['branch', 'location', 'case', 'extension']:
            if not counters[category]:
                continue
                
            print(f"\n{category.capitalize()} distribution:")
            for value, count in sorted(counters[category].items(), key=lambda x: x[1], reverse=True):
                print(f"  {value}: {count} ({count/files_with_readme*100:.1f}%)")
        
        # Print top combinations
        print("\nMost common combinations (branch\\\\location\\\\case\\\\extension):")
        for combo, count in sorted(counters['combination'].items(), key=lambda x: x[1], reverse=True)[:5]:
            print(f"  {combo}: {count} ({count/files_with_readme*100:.1f}%)")
        
        # Show files without READMEs if any
        if files_without_readme:
            print(f"\nFiles without READMEs ({len(files_without_readme)}):")
            for i, filename in enumerate(files_without_readme[-5:], 1):  # Show last 5
                print(f"  {i}. {filename}")
            if len(files_without_readme) > 5:
                print(f"  ... and {len(files_without_readme) - 5} more")
        
        print("\n" + "-"*60)

# Print final statistics
print("\n=== Final Statistics ===")
print(f"Total files processed: {total_files}")
print(f"Files with README: {files_with_readme} ({(files_with_readme/total_files*100):.1f}%)")
print(f"Files without README: {len(files_without_readme)} ({(len(files_without_readme)/total_files*100):.1f}%)")

if files_without_readme:
    print("\nFiles without READMEs:")
    for i, filename in enumerate(files_without_readme, 1):
        print(f"  {i}. {filename}")

# Print individual counts
for category in ['branch', 'location', 'case', 'extension']:
    print(f"\n{category.capitalize()} distribution:")
    for value, count in sorted(counters[category].items(), key=lambda x: x[1], reverse=True):
        print(f"  {value}: {count} ({(count/files_with_readme*100):.1f}%)")

# Print combination counts
print("\nMost common combinations (branch\\location\\case\\extension):")
for combo, count in sorted(counters['combination'].items(), key=lambda x: x[1], reverse=True)[:10]:  # Top 10 combinations
    print(f"  {combo}: {count} ({(count/files_with_readme*100):.1f}%)")