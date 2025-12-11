"""Detailed verification script for UNDERWORLD v0.2."""
import json
import os

# Find the most recent output file
output_dir = "output"
files = [f for f in os.listdir(output_dir) if f.endswith('.json')]
latest_file = sorted(files)[-1]
filepath = os.path.join(output_dir, latest_file)

with open(filepath, 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"=== UNDERWORLD v{data.get('version', '0.1')} Check ===")
print(f"File: {latest_file}")
print()

stats = data['stats']
print(f"Agents: {stats['total_agents']}")
print(f"Days: {data['current_day']}")
print(f"Employment: {stats['employment_rate']*100:.1f}%")
print(f"Avg Money: ${stats['average_money']:.2f}")
print(f"Avg Mood: {stats['average_mood']:.1f}%")
print(f"Avg Confidence: {stats.get('average_confidence', 50):.1f}%")
print()

# v0.2 Economy
if 'economy' in data:
    eco = data['economy']
    print(f"=== ECONOMY ===")
    print(f"Inflation: {eco['inflation']:.3f}")
    print(f"Job Market: {eco['job_market']:.3f}")
    print(f"Opportunity: {eco['opportunity_level']:.3f}")
    print()

# v0.2 Events
if 'events' in data:
    events = data['events']
    print(f"=== EVENTS ===")
    print(f"Total events triggered: {events['total_events']}")
    print(f"Active: {events['active_events']}")
    print()

# Sample agent with v0.2 data
if data['agents']:
    agent = data['agents'][0]
    print(f"=== SAMPLE AGENT: {agent['name']} ===")
    print(f"State: ${agent['state']['money']:.0f} | Mood {agent['state']['mood']:.0f}%")

    if 'drives' in agent:
        print(f"Drives: {agent['drives']['primary']} / {agent['drives']['secondary']}")

    if 'emotions' in agent:
        print(f"Confidence: {agent['emotions']['confidence']:.1f}%")
        print(f"Description: {agent['emotions']['description']}")

    if 'spending' in agent:
        print(f"Spending: {agent['spending']['description']}")

    if 'narrative' in agent:
        print(f"\nLife Story: {agent['narrative']['life_story'][:200]}...")

    print()

# Archetype check
strivers, stuck, spirals = [], [], []
for agent in data['agents']:
    money = agent['state']['money']
    mood = agent['state']['mood']
    if money > 50 and mood > 40:
        strivers.append(agent['name'])
    elif money < -200 or (mood < 30 and money < 0):
        spirals.append(agent['name'])
    else:
        stuck.append(agent['name'])

print(f"=== ARCHETYPES ===")
print(f"Strivers ({len(strivers)}): {', '.join(strivers[:5])}")
print(f"Stuck ({len(stuck)}): {', '.join(stuck[:5])}")
print(f"Spirals ({len(spirals)}): {', '.join(spirals[:5])}")
