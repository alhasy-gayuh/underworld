"""Detailed verification script for UNDERWORLD balance."""
import json
import os

# Find the most recent output file
output_dir = "output"
files = [f for f in os.listdir(output_dir) if f.endswith('.json')]
latest_file = sorted(files)[-1]
filepath = os.path.join(output_dir, latest_file)

with open(filepath, 'r') as f:
    data = json.load(f)

print(f"=== UNDERWORLD Balance Check ===")
print(f"File: {latest_file}")
print()

stats = data['stats']
print(f"Agents: {stats['total_agents']}")
print(f"Days: {data['current_day']}")
print(f"Employment: {stats['employment_rate']*100:.1f}%")
print(f"Avg Money: ${stats['average_money']:.2f}")
print(f"Avg Mood: {stats['average_mood']:.1f}%")
print(f"Avg Skill: {stats['average_skill']:.1f}")
print(f"Avg Reputation: {stats['average_reputation']:.1f}")
print()

# Classify agents into archetypes
strivers = []  # Positive money + employed or high skill
stuck = []     # Around $0, average mood
spirals = []   # Deep debt, low mood

for agent in data['agents']:
    money = agent['state']['money']
    mood = agent['state']['mood']
    skill = agent['state']['skill']
    job = agent['state']['job']

    if money > 50 and mood > 40:
        strivers.append(agent)
    elif money < -200 or (mood < 30 and money < 0):
        spirals.append(agent)
    else:
        stuck.append(agent)

print(f"=== ARCHETYPE DISTRIBUTION ===")
print(f"Strivers (success): {len(strivers)} ({len(strivers)/len(data['agents'])*100:.0f}%)")
print(f"Stuck (baseline):   {len(stuck)} ({len(stuck)/len(data['agents'])*100:.0f}%)")
print(f"Spirals (falling):  {len(spirals)} ({len(spirals)/len(data['agents'])*100:.0f}%)")
print()

# Show sample from each
if strivers:
    s = strivers[0]
    print(f"Sample Striver: {s['name']} - ${s['state']['money']:.0f}, mood {s['state']['mood']:.0f}, job: {s['state']['job']}")
if stuck:
    s = stuck[0]
    print(f"Sample Stuck:   {s['name']} - ${s['state']['money']:.0f}, mood {s['state']['mood']:.0f}, job: {s['state']['job']}")
if spirals:
    s = spirals[0]
    print(f"Sample Spiral:  {s['name']} - ${s['state']['money']:.0f}, mood {s['state']['mood']:.0f}, job: {s['state']['job']}")

print()
print(f"Actions: {stats['action_distribution']}")
