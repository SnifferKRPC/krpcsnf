from typing import List, NamedTuple, Optional, Tuple

Position = Tuple[float, float, float]
Quaternion = Tuple[float, float, float, float]


class MarkerPose(NamedTuple):
    position: Position
    quaternion: Quaternion


class ScoreBand(NamedTuple):
    radius: float
    level: int


class AngleBand(NamedTuple):
    angle: float
    level: int


class Attitude(NamedTuple):
    quaternion: Quaternion
    centering_bands: List[AngleBand]
    roll_bands: List[AngleBand]


class KRPCCheckpoint(NamedTuple):
    checkpoint_id: int
    position: Position
    marker_pose: Optional[MarkerPose]
    score_bands: List[ScoreBand]
    attitude: Optional[Attitude]
