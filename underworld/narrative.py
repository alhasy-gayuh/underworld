"""
UNDERWORLD v0.2 - Narrative Module
Story generation for agent life events.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Optional, TYPE_CHECKING
from enum import Enum
import random

if TYPE_CHECKING:
    from .state import State
    from .emotions import EmotionalState
    from .drives import AgentDrives
    from .social import SocialState


class NarrativeTrigger(Enum):
    """Triggers for narrative generation."""
    # Job events
    JOB_FOUND = "job_found"
    JOB_LOST = "job_lost"
    PROMOTED = "promoted"
    QUIT_JOB = "quit_job"

    # Financial events
    ESCAPED_DEBT = "escaped_debt"
    FELL_INTO_DEBT = "fell_into_debt"
    BECAME_WEALTHY = "became_wealthy"
    BROKE = "broke"

    # Emotional events
    CONFIDENCE_HIGH = "confidence_high"
    CONFIDENCE_LOW = "confidence_low"
    DESPAIR = "despair"
    TRYING_NEW_APPROACH = "trying_new_approach"

    # Social events
    MADE_FRIEND = "made_friend"
    MADE_RIVAL = "made_rival"
    LONELY = "lonely"
    INSPIRED_BY_FRIEND = "inspired_by_friend"

    # Achievement events
    SKILL_MILESTONE = "skill_milestone"
    REPUTATION_HIGH = "reputation_high"
    REPUTATION_LOW = "reputation_low"

    # Daily default
    ROUTINE_DAY = "routine_day"


# Narrative templates (Indonesian for natural feel)
NARRATIVE_TEMPLATES: Dict[NarrativeTrigger, List[str]] = {
    NarrativeTrigger.JOB_FOUND: [
        "{name} akhirnya mendapat pekerjaan setelah {days} hari mencari.",
        "{name} berhasil diterima kerja sebagai {job}. Harapan baru muncul.",
        "Setelah perjuangan panjang, {name} mendapat pekerjaan.",
    ],
    NarrativeTrigger.JOB_LOST: [
        "{name} kehilangan pekerjaannya. Masa-masa sulit dimulai.",
        "Hari yang berat bagi {name}: pekerjaannya hilang.",
    ],
    NarrativeTrigger.PROMOTED: [
        "{name} dipromosikan menjadi {job}! Kerja keras terbayar.",
        "Kabar baik untuk {name}: naik jabatan menjadi {job}.",
    ],
    NarrativeTrigger.QUIT_JOB: [
        "{name} memutuskan resign. Langkah berani atau nekat?",
        "Dengan berat hati, {name} mengundurkan diri dari pekerjaannya.",
    ],
    NarrativeTrigger.ESCAPED_DEBT: [
        "{name} akhirnya terbebas dari hutang. Lega!",
        "Setelah berjuang, {name} berhasil melunasi semua hutang.",
    ],
    NarrativeTrigger.FELL_INTO_DEBT: [
        "{name} mulai terjerat hutang. Situasi semakin sulit.",
        "Keuangan {name} memburuk. Hutang mulai menumpuk.",
    ],
    NarrativeTrigger.BECAME_WEALTHY: [
        "{name} berhasil menabung banyak. Masa depan cerah!",
        "Kerja keras {name} terbayar dengan tabungan yang sehat.",
    ],
    NarrativeTrigger.BROKE: [
        "{name} kehabisan uang. Bagaimana besok?",
        "Kantong {name} kosong. Perlu strategi baru.",
    ],
    NarrativeTrigger.CONFIDENCE_HIGH: [
        "{name} sedang percaya diri tinggi setelah rangkaian kesuksesan.",
        "Momentum positif membangun kepercayaan diri {name}.",
    ],
    NarrativeTrigger.CONFIDENCE_LOW: [
        "{name} mulai meragukan dirinya sendiri.",
        "Kepercayaan diri {name} terguncang.",
    ],
    NarrativeTrigger.DESPAIR: [
        "{name} tertekan setelah gagal {count} kali berturut-turut.",
        "Kegagalan beruntun membuat {name} hampir putus asa.",
    ],
    NarrativeTrigger.TRYING_NEW_APPROACH: [
        "{name} memutuskan mencoba pendekatan baru.",
        "Tidak menyerah, {name} mengubah strateginya.",
    ],
    NarrativeTrigger.MADE_FRIEND: [
        "{name} mendapat teman baru: {other}.",
        "Persahabatan terjalin antara {name} dan {other}.",
    ],
    NarrativeTrigger.MADE_RIVAL: [
        "Hubungan {name} dan {other} memburuk menjadi persaingan.",
        "{name} kini memiliki rival: {other}.",
    ],
    NarrativeTrigger.LONELY: [
        "{name} merasa kesepian akhir-akhir ini.",
        "Tanpa banyak teman, {name} merasa terisolasi.",
    ],
    NarrativeTrigger.INSPIRED_BY_FRIEND: [
        "{name} terinspirasi melihat keberhasilan {other}.",
        "Kesuksesan {other} memotivasi {name} untuk berusaha lebih keras.",
    ],
    NarrativeTrigger.SKILL_MILESTONE: [
        "{name} mencapai level skill {skill}. Kemampuannya berkembang!",
        "Belajar terus-menerus membuahkan hasil: skill {name} meningkat.",
    ],
    NarrativeTrigger.REPUTATION_HIGH: [
        "{name} kini dikenal baik di komunitasnya.",
        "Reputasi {name} semakin cemerlang.",
    ],
    NarrativeTrigger.REPUTATION_LOW: [
        "Reputasi {name} memburuk. Perlu perbaikan.",
        "{name} perlu membangun kembali nama baiknya.",
    ],
    NarrativeTrigger.ROUTINE_DAY: [
        "{name} menjalani hari biasa tanpa kejadian penting.",
        "Hari berlalu seperti biasa untuk {name}.",
        "Tidak ada yang istimewa terjadi pada {name} hari ini.",
        "{name} melakukan rutinitas hariannya.",
    ],
}


@dataclass
class NarrativeEntry:
    """A single narrative entry."""
    day: int
    trigger: NarrativeTrigger
    text: str
    importance: float = 0.5  # 0-1, for filtering

    def to_dict(self) -> dict:
        return {
            "day": self.day,
            "trigger": self.trigger.value,
            "text": self.text,
            "importance": self.importance,
        }


class NarrativeGenerator:
    """Generates story narratives for agents."""

    def __init__(self, agent_name: str):
        self.agent_name = agent_name
        self.entries: List[NarrativeEntry] = []
        self.max_entries: int = 50

    def generate(
        self,
        day: int,
        trigger: NarrativeTrigger,
        importance: float = 0.5,
        **kwargs,
    ) -> str:
        """
        Generate a narrative for a trigger.
        kwargs can include: job, days, count, other, skill
        """
        templates = NARRATIVE_TEMPLATES.get(trigger, NARRATIVE_TEMPLATES[NarrativeTrigger.ROUTINE_DAY])
        template = random.choice(templates)

        # Fill in placeholders
        text = template.format(
            name=self.agent_name,
            job=kwargs.get("job", "pekerja"),
            days=kwargs.get("days", 0),
            count=kwargs.get("count", 0),
            other=kwargs.get("other", "seseorang"),
            skill=kwargs.get("skill", 0),
        )

        entry = NarrativeEntry(
            day=day,
            trigger=trigger,
            text=text,
            importance=importance,
        )

        self.entries.append(entry)

        # Trim old entries
        if len(self.entries) > self.max_entries:
            # Keep important ones
            self.entries.sort(key=lambda e: e.importance, reverse=True)
            self.entries = self.entries[:self.max_entries]
            self.entries.sort(key=lambda e: e.day)

        return text

    def generate_routine(self, day: int) -> str:
        """Generate a routine day narrative (low importance)."""
        return self.generate(day, NarrativeTrigger.ROUTINE_DAY, importance=0.1)

    def get_recent_narratives(self, count: int = 5) -> List[NarrativeEntry]:
        """Get most recent narratives."""
        return self.entries[-count:]

    def get_important_narratives(self, min_importance: float = 0.5) -> List[NarrativeEntry]:
        """Get narratives above importance threshold."""
        return [e for e in self.entries if e.importance >= min_importance]

    def get_life_story(self) -> str:
        """Get agent's life story as a narrative summary."""
        important = self.get_important_narratives(0.4)
        if not important:
            return f"{self.agent_name} menjalani hidup tanpa banyak kejadian penting."

        story_parts = [e.text for e in important[:10]]
        return " ".join(story_parts)

    def to_dict(self) -> dict:
        return {
            "entries": [e.to_dict() for e in self.entries[-20:]],
            "total_entries": len(self.entries),
            "life_story": self.get_life_story(),
        }


def detect_narrative_triggers(
    agent_name: str,
    day: int,
    old_state: Dict,
    new_state: Dict,
    action: str,
    success: bool,
    emotions: Optional["EmotionalState"] = None,
    social: Optional["SocialState"] = None,
) -> List[tuple]:
    """
    Detect narrative triggers based on state changes.
    Returns list of (trigger, importance, kwargs).
    """
    triggers = []

    # Job changes
    if old_state.get("job") == "unemployed" and new_state.get("job") != "unemployed":
        days_unemployed = old_state.get("days_unemployed", 0)
        triggers.append((
            NarrativeTrigger.JOB_FOUND,
            0.9,
            {"job": new_state["job"], "days": days_unemployed}
        ))

    if action == "quit_job" and success:
        triggers.append((NarrativeTrigger.QUIT_JOB, 0.8, {}))

    # Financial changes
    if old_state.get("money", 0) < 0 and new_state.get("money", 0) >= 0:
        triggers.append((NarrativeTrigger.ESCAPED_DEBT, 0.85, {}))

    if old_state.get("money", 0) >= 0 and new_state.get("money", 0) < 0:
        triggers.append((NarrativeTrigger.FELL_INTO_DEBT, 0.7, {}))

    if new_state.get("money", 0) > 500 and old_state.get("money", 0) <= 500:
        triggers.append((NarrativeTrigger.BECAME_WEALTHY, 0.8, {}))

    # Emotional triggers
    if emotions:
        if emotions.streak_failure >= 4:
            triggers.append((
                NarrativeTrigger.DESPAIR,
                0.75,
                {"count": emotions.streak_failure}
            ))
        elif emotions.streak_success >= 4:
            triggers.append((NarrativeTrigger.CONFIDENCE_HIGH, 0.6, {}))

    # Skill milestones
    old_skill = old_state.get("skill", 0)
    new_skill = new_state.get("skill", 0)
    for milestone in [25, 50, 75, 100]:
        if old_skill < milestone <= new_skill:
            triggers.append((
                NarrativeTrigger.SKILL_MILESTONE,
                0.7,
                {"skill": milestone}
            ))

    # Reputation changes
    old_rep = old_state.get("reputation", 50)
    new_rep = new_state.get("reputation", 50)
    if old_rep < 70 and new_rep >= 70:
        triggers.append((NarrativeTrigger.REPUTATION_HIGH, 0.6, {}))
    if old_rep >= 30 and new_rep < 30:
        triggers.append((NarrativeTrigger.REPUTATION_LOW, 0.6, {}))

    # Loneliness (if social state available)
    if social and social.loneliness > 70:
        triggers.append((NarrativeTrigger.LONELY, 0.5, {}))

    return triggers
