# RA7 LEVEL - isolated account roster (does not interact with game protocol/workers)
import json, os, re, time


def _path(base_dir):
    return os.path.join(base_dir, 'account_roster.json')


def load_rosters(base_dir):
    path = _path(base_dir)
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_rosters(base_dir, data):
    path = _path(base_dir)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def list_accounts(base_dir, owner):
    rows = load_rosters(base_dir).get(owner, [])
    result = []
    for i, row in enumerate(rows):
        item = dict(row)
        item['slot'] = i + 1
        item['squad'] = (i // 4) + 1
        result.append(item)
    return result


def add_account(base_dir, owner, uid, target_level=9):
    uid = str(uid or '').strip()
    if not re.fullmatch(r'\d{5,20}', uid):
        return False, 'ID must contain 5 to 20 digits.'
    try:
        target_level = int(target_level)
    except (TypeError, ValueError):
        return False, 'Target level must be a number.'
    if not 2 <= target_level <= 100:
        return False, 'Target level must be between 2 and 100.'
    data = load_rosters(base_dir)
    rows = data.setdefault(owner, [])
    if any(str(x.get('uid')) == uid for x in rows):
        return False, 'This ID is already saved.'
    rows.append({'uid': uid, 'target_level': target_level, 'status': 'waiting', 'approved': False, 'created_at': int(time.time())})
    save_rosters(base_dir, data)
    return True, 'Account added to the roster.'


def update_account(base_dir, owner, uid, action):
    data = load_rosters(base_dir)
    rows = data.get(owner, [])
    for row in rows:
        if str(row.get('uid')) != str(uid):
            continue
        if action == 'approve':
            row['approved'] = True
            row['status'] = 'approved'
        elif action == 'hold':
            row['approved'] = False
            row['status'] = 'waiting'
        elif action == 'reached':
            row['approved'] = False
            row['status'] = 'approval_required'
        else:
            return False, 'Unknown action.'
        save_rosters(base_dir, data)
        return True, 'Roster updated.'
    return False, 'Account not found.'


def delete_account(base_dir, owner, uid):
    data = load_rosters(base_dir)
    rows = data.get(owner, [])
    kept = [x for x in rows if str(x.get('uid')) != str(uid)]
    if len(kept) == len(rows):
        return False, 'Account not found.'
    data[owner] = kept
    save_rosters(base_dir, data)
    return True, 'Account removed.'
