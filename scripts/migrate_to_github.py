import sys
import os
import json
import subprocess
import re

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8')

GH_CLI = r"C:\Program Files\GitHub CLI\gh.exe"

def run_cmd(cmd, capture_output=True, input_str=None):
    res = subprocess.run(cmd, capture_output=capture_output, text=True, encoding="utf-8", input=input_str)
    if res.returncode != 0:
        print(f"Error running {' '.join(cmd)}:")
        print(f"Stdout: {res.stdout}")
        print(f"Stderr: {res.stderr}")
        sys.exit(res.returncode)
    return res.stdout.strip() if capture_output else None

def get_repo_details():
    try:
        url = run_cmd(["git", "remote", "get-url", "origin"])
    except Exception:
        print("Error: Not a git repository or no remote origin set.")
        sys.exit(1)
        
    m = re.search(r"github\.com[:/]([^/]+)/([^/.]+)", url)
    if not m:
        print(f"Error: Could not parse owner/repo from remote URL: {url}")
        sys.exit(1)
        
    owner, repo = m.groups()
    if repo.endswith(".git"):
        repo = repo[:-4]
    return owner, repo

def parse_project_plan(filepath):
    if not os.path.exists(filepath):
        print(f"Error: Project plan file not found at '{filepath}'")
        sys.exit(1)
        
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
        
    lines = content.splitlines()
    phases_table_lines = []
    in_table = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and "Phase" in stripped and "Issues" in stripped:
            in_table = True
            continue
        if in_table:
            if stripped.startswith("|"):
                # Skip separator lines like |---|---|
                if not all(c in "-| " for c in stripped):
                    phases_table_lines.append(stripped)
            else:
                in_table = False
                
    phases = []
    for line in phases_table_lines:
        parts = [p.strip() for p in line.split("|") if p.strip() != ""]
        if len(parts) >= 2:
            phase_col = parts[0]
            issues_col = parts[1]
            
            # Extract phase number and name (bold formatting)
            m = re.search(r"\*\*(?:Phase\s+)?(\d+)\s*[—\-]\s*(.*?)\*\*", phase_col)
            if m:
                phase_num = int(m.group(1))
                phase_name_raw = m.group(2).strip()
            else:
                m_bold = re.search(r"\*\*(.*?)\*\*", phase_col)
                if m_bold:
                    phase_name_raw = m_bold.group(1).strip()
                    m_num = re.search(r"(\d+)", phase_name_raw)
                    phase_num = int(m_num.group(1)) if m_num else len(phases) + 1
                else:
                    phase_name_raw = phase_col
                    phase_num = len(phases) + 1
            
            # Extract issue numbers
            issue_nums = [int(x) for x in re.findall(r"#(\d+)", issues_col)]
            
            phases.append({
                "number": phase_num,
                "name": f"Phase {phase_num} — {phase_name_raw}" if not phase_name_raw.startswith("Phase") else phase_name_raw,
                "issues": issue_nums,
                "description": ""
            })
            
    # Now find descriptions from the "Milestone acceptance tests" section
    sections = content.split("###")
    for sec in sections[1:]:
        sec_lines = sec.strip().splitlines()
        if not sec_lines:
            continue
        title = sec_lines[0].strip()
        matched_phase = None
        for p in phases:
            # Match phase number or phase name raw content
            name_part = p['name'].split("—")[-1].strip().lower()
            if f"Phase {p['number']}" in title or name_part in title.lower():
                matched_phase = p
                break
        if matched_phase:
            desc = "\n".join(sec_lines[1:]).strip()
            # If the description has a trailing markdown header or separator, truncate it
            next_sep = desc.find("\n---")
            if next_sep != -1:
                desc = desc[:next_sep].strip()
            matched_phase["description"] = desc

    return phases

def get_existing_milestones(owner, repo):
    print("Fetching existing milestones...")
    stdout = run_cmd([GH_CLI, "api", f"repos/{owner}/{repo}/milestones?state=all"])
    milestones = json.loads(stdout)
    return {m["title"]: m for m in milestones}

def create_milestone(owner, repo, title, description, existing_milestones):
    if title in existing_milestones:
        print(f"Milestone '{title}' already exists. Skipping.")
        return existing_milestones[title]
    
    print(f"Creating milestone: '{title}'...")
    stdout = run_cmd([
        GH_CLI, "api", f"repos/{owner}/{repo}/milestones",
        "-f", f"title={title}",
        "-f", f"description={description}"
    ])
    return json.loads(stdout)

def setup_labels(owner, repo, num_phases):
    labels = [
        {"name": "blocked", "color": "d73a4a", "description": "Blocked by another issue"},
        {"name": "ready", "color": "0e8a16", "description": "Unblocked and ready for TDD development"}
    ]
    for i in range(1, num_phases + 1):
        labels.append({
            "name": f"phase-{i}",
            "color": "c5def5",
            "description": f"Phase {i} tasks"
        })
        
    for l in labels:
        print(f"Setting up label '{l['name']}'...")
        run_cmd([
            GH_CLI, "label", "create", l["name"],
            "-f",
            "--color", l["color"],
            "--description", l["description"],
            "-R", f"{owner}/{repo}"
        ])

def fetch_all_issues(owner, repo):
    print("Fetching all issues from repository...")
    stdout = run_cmd([GH_CLI, "api", f"repos/{owner}/{repo}/issues?per_page=100&state=all"])
    return json.loads(stdout)

def calculate_blockers(issues):
    # Map issue number to its open/closed state
    issue_states = {iss["number"]: iss["state"] for iss in issues}
    issue_ref_pattern = re.compile(r"#(\d+)")
    
    issue_blockers = {}
    for iss in issues:
        num = iss["number"]
        body = iss["body"] or ""
        
        idx = body.lower().find("blocked by")
        blocks = []
        if idx != -1:
            section_text = body[idx:]
            next_header = section_text.find("\n##", 1)
            if next_header != -1:
                section_text = section_text[:next_header]
            blocks = [int(n) for n in issue_ref_pattern.findall(section_text)]
            # Filter blockers: we only care if the blocking issue is currently open
            blocks = [b for b in blocks if b in issue_states and issue_states[b] == "open"]
            
        issue_blockers[num] = sorted(list(set(blocks)))
        
    return issue_blockers

def main():
    owner, repo = get_repo_details()
    repo_full = f"{owner}/{repo}"
    print(f"Target repository: {repo_full}")
    
    plan_path = os.path.join("docs", "PROJECT_PLAN.md")
    phases = parse_project_plan(plan_path)
    if not phases:
        print("Error: Could not parse any phases from PROJECT_PLAN.md.")
        sys.exit(1)
        
    print(f"Parsed {len(phases)} phases from {plan_path}:")
    for p in phases:
        print(f"  - {p['name']} ({len(p['issues'])} issues)")
        
    # 1. Setup labels
    setup_labels(owner, repo, len(phases))
    
    # 2. Setup Milestones
    existing_milestones = get_existing_milestones(owner, repo)
    milestone_objects = {}
    for p in phases:
        m = create_milestone(owner, repo, p["name"], p["description"], existing_milestones)
        milestone_objects[p["name"]] = m
        
    # 3. Fetch current issues to dynamically calculate blocker/ready status
    issues = fetch_all_issues(owner, repo)
    issue_blockers = calculate_blockers(issues)
    
    # 4. Map issue number -> (milestone_title, phase_label, is_ready)
    issue_configs = {}
    for p in phases:
        phase_lbl = f"phase-{p['number']}"
        for num in p["issues"]:
            blockers = issue_blockers.get(num, [])
            is_ready = len(blockers) == 0
            issue_configs[num] = (p["name"], phase_lbl, is_ready)
            
    print("Updating issues on GitHub...")
    for num, (m_title, phase_lbl, is_ready) in sorted(issue_configs.items()):
        lbl_to_add = f"{phase_lbl}," + ("ready" if is_ready else "blocked")
        lbl_to_remove = "blocked" if is_ready else "ready"
        
        print(f"Updating issue #{num}: Milestone='{m_title}', AddLabel='{lbl_to_add}'...")
        run_cmd([
            GH_CLI, "issue", "edit", str(num),
            "--milestone", m_title,
            "--add-label", lbl_to_add,
            "--remove-label", lbl_to_remove,
            "-R", repo_full
        ])
        
    # 5. Setup Project Board
    project_title = f"{repo.replace('-', ' ').title()} Board"
    print(f"Checking for existing project board named '{project_title}'...")
    proj_list_out = run_cmd([GH_CLI, "project", "list", "--owner", owner, "--format", "json"])
    proj_list = json.loads(proj_list_out)
    
    project = next((p for p in proj_list.get("projects", []) if p["title"] == project_title), None)
    
    if project:
        print(f"Found existing project '{project_title}' (Number: {project['number']}).")
    else:
        print(f"Creating new project '{project_title}'...")
        proj_create_out = run_cmd([
            GH_CLI, "project", "create",
            "--owner", owner,
            "--title", project_title,
            "--format", "json"
        ])
        project = json.loads(proj_create_out)
        print(f"Created project: {project['title']} (Number: {project['number']})")
        
    proj_number = project["number"]
    proj_id = project["id"]
    
    print(f"Linking project #{proj_number} to repository {repo_full}...")
    try:
        run_cmd([GH_CLI, "project", "link", str(proj_number), "--owner", owner, "--repo", repo])
    except Exception as e:
        print(f"Project link warning (might already be linked): {e}")
        
    # List fields to check Status field
    print("Listing project fields...")
    fields_out = run_cmd([GH_CLI, "project", "field-list", str(proj_number), "--owner", owner, "--format", "json"])
    fields = json.loads(fields_out).get("fields", [])
    
    tdd_status_field = next((f for f in fields if f["name"] == "TDD Status"), None)
    if tdd_status_field:
        print(f"Found existing custom TDD Status field (ID: {tdd_status_field['id']}).")
        new_status = tdd_status_field
    else:
        print("Creating custom TDD Status field with TDD columns...")
        new_status_out = run_cmd([
            GH_CLI, "project", "field-create", str(proj_number),
            "--owner", owner,
            "--name", "TDD Status",
            "--data-type", "SINGLE_SELECT",
            "--single-select-options", "Backlog,Ready (Unblocked),TDD In Progress,In Review,Done",
            "--format", "json"
        ])
        new_status = json.loads(new_status_out)
        
    new_field_id = new_status["id"]
    options = new_status["options"]
    option_map = {opt["name"]: opt["id"] for opt in options}
    
    # Add issues to the project board
    print("Adding issues to the project board...")
    for num, (m_title, phase_lbl, is_ready) in sorted(issue_configs.items()):
        issue_url = f"https://github.com/{repo_full}/issues/{num}"
        print(f"Adding issue #{num} to project...")
        item_add_out = run_cmd([
            GH_CLI, "project", "item-add", str(proj_number),
            "--owner", owner,
            "--url", issue_url,
            "--format", "json"
        ])
        item = json.loads(item_add_out)
        item_id = item["id"]
        
        target_column = "Ready (Unblocked)" if is_ready else "Backlog"
        target_opt_id = option_map[target_column]
        
        print(f"Moving issue #{num} (item ID: {item_id}) to '{target_column}' column...")
        run_cmd([
            GH_CLI, "project", "item-edit",
            "--id", item_id,
            "--project-id", proj_id,
            "--field-id", new_field_id,
            "--single-select-option-id", target_opt_id
        ])
        
    # 6. Minimize docs/PROJECT_PLAN.md
    print(f"Minimizing local project plan: {plan_path}...")
    with open(plan_path, "r", encoding="utf-8") as f:
        full_content = f.read()
        
    # Look for the Document Map section to keep the static guidelines
    idx = re.search(r"## Document\s+[Mm]ap", full_content)
    if not idx:
        idx = re.search(r"## TDD\s+[Ww]orkflow", full_content)
        
    if idx:
        static_part = full_content[idx.start():]
    else:
        static_part = ""
        
    minimized_header = f"""# {repo.replace('-', ' ').title()} — Project Plan

Project tracking and status have been migrated to GitHub infrastructure to provide a live, conflict-free view of project progress and metrics.

- **Project Board**: [{project_title}]({project.get('url', f'https://github.com/users/{owner}/projects/{proj_number}')}) (visualizes issues across Backlog, Ready (Unblocked), TDD In Progress, In Review, and Done columns).
- **Phases / Milestones**: [GitHub Milestones](https://github.com/{repo_full}/milestones) (shows completion status of Phase 1 through Phase {len(phases)}).
- **What's Unblocked**: [Ready Issues](https://github.com/{repo_full}/issues?q=is%3Aopen+is%3Aissue+label%3Aready) (live view of issues that have all dependencies resolved and are ready for TDD).

---

"""
    
    with open(plan_path, "w", encoding="utf-8") as f:
        f.write(minimized_header + static_part)
        
    print("Migration and project plan minimization completed successfully!")

if __name__ == "__main__":
    main()
