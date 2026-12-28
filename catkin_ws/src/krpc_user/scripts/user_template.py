#!/usr/bin/python3
# -*- coding:utf-8 -*-
import json
import math
from typing import Any, Dict, NamedTuple, Optional, Tuple

import actionlib
import rospy
from geometry_msgs.msg import PoseStamped
from ib2_msgs.msg import (
    CtlCommandAction,
    CtlCommandGoal,
    CtlCommandResult,
    CtlStatusType,
)
from krpc_ib2_msgs.msg import (
    CheckpointPassedAction,
    CheckpointPassedGoal,
    CheckpointPassedResult,
)
from krpc_ib2_msgs.srv import (
    CheckPoints,
    CheckPointsResponse,
    MissionFinished,
    MissionFinishedResponse,
    MissionStart,
    MissionStartResponse,
)
from platform_msgs.msg import UserLogic
from platform_msgs.srv import (
    StopProcessingUserNode,
    StopProcessingUserNodeRequest,
    StopProcessingUserNodeResponse,
)

from catkin_ws.src.krpc_user.scripts.models import KRPCCheckpoint

Position = Tuple[float, float, float]
Quaternion = Tuple[float, float, float, float]


class CheckpointTarget(NamedTuple):
    checkpoint_id: int
    position: Position
    quaternion: Quaternion


DEFAULT_TARGET = CheckpointTarget(1, (0.0, 0.0, 0.0), (0.0, 0.0, 0.0, 1.0))


def coordinate(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int, str)):
        raise ValueError("Expected a numeric coordinate")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("Non-finite coordinate")
    return number


class UserTemplate:
    def __init__(self) -> None:
        rospy.init_node("krpc_user")

        # Action client
        self.__command = actionlib.SimpleActionClient("/ctl/command", CtlCommandAction)
        self.__checkpoint_client = actionlib.SimpleActionClient(
            "/event/checkpoint_passed", CheckpointPassedAction
        )

        # Service client
        self.__mission_start = rospy.ServiceProxy("/event/mission_start", MissionStart)
        self.__mission_finished = rospy.ServiceProxy(
            "/event/mission_finished", MissionFinished
        )
        self.__checkpoints = rospy.ServiceProxy("/mission/get_checkpoints", CheckPoints)

        # Subscriber
        self.__subscriber_start = rospy.Subscriber(
            "/ib2_user/start", UserLogic, self.__callback_start
        )  # DO NOT REMOVE THIS LINE

        # Service server
        self.__stop_processing_server = rospy.Service(
            "/ib2_user/stop", StopProcessingUserNode, self.__stop_processing
        )  # DO NOT REMOVE THIS LINE

        self.__started = False
        self.__action_active = False
        rospy.set_param("/ib2_user/ready", True)  # DO NOT REMOVE THIS LINE

    def __notify_mission_start(self) -> bool:
        rospy.wait_for_service("/event/mission_start")
        res: MissionStartResponse = self.__mission_start()
        rospy.loginfo(
            "mission_start result: success=%s message=%s", res.success, res.message
        )
        return res.success

    def __notify_mission_finished(self) -> bool:
        rospy.wait_for_service("/event/mission_finished")
        res: MissionFinishedResponse = self.__mission_finished()
        rospy.loginfo(
            "mission_finished result: success=%s message=%s", res.success, res.message
        )
        return res.success

    def __notify_checkpoint_passed(self, checkpoint_id: int) -> bool:
        rospy.loginfo("notify checkpoint_id=%d passed", checkpoint_id)
        self.__checkpoint_client.wait_for_server()
        goal = CheckpointPassedGoal()
        goal.checkpoint_id = checkpoint_id
        self.__checkpoint_client.send_goal(goal)
        while not rospy.is_shutdown():
            if self.__checkpoint_client.wait_for_result(rospy.Duration(0.2)):
                result: Optional[CheckpointPassedResult] = (
                    self.__checkpoint_client.get_result()
                )
                rospy.loginfo("checkpoint_passed result: %s", result)
                return result is not None and result.success
        if rospy.is_shutdown():
            self.__checkpoint_client.cancel_goal()
            rospy.logwarn("checkpoint_passed action cancelled by node shutdown")
        return False

    @staticmethod
    def __get_checkpoint_id(checkpoint: Dict[str, object]) -> Optional[int]:
        for key in ("checkpoint_id", "checkpointid", "id"):
            if key in checkpoint:
                value = checkpoint[key]
                if isinstance(value, bool) or not isinstance(value, (int, str)):
                    raise ValueError("Invalid checkpoint ID")
                return int(value)
        return None

    def __resolve_first_checkpoint_target(self) -> CheckpointTarget:
        rospy.wait_for_service("/mission/get_checkpoints")
        response: CheckPointsResponse = self.__checkpoints()
        rospy.loginfo(
            "get_checkpoints result: success=%s message=%s",
            response.success,
            response.message,
        )
        if not response.success:
            return DEFAULT_TARGET

        try:
            payload: object = json.loads(response.message)
            if not isinstance(payload, dict):
                raise ValueError("Expected a JSON object")
            checkpoints = payload.get("checkpoints", payload.get("Checkpoints"))
            if not isinstance(checkpoints, list):
                raise ValueError("Expected a checkpoint list")

            first_id: Optional[int] = None
            first: Dict[str, object] = {}
            for item in checkpoints:
                if not isinstance(item, dict):
                    continue
                checkpoint_id = self.__get_checkpoint_id(item)
                if checkpoint_id is not None and (
                    first_id is None or checkpoint_id < first_id
                ):
                    first_id = checkpoint_id
                    first = item

            if first_id is None:
                raise ValueError("No checkpoint IDs found")

            pos = first.get("position", list(DEFAULT_TARGET.position))
            if not isinstance(pos, list) or len(pos) < 3:
                raise ValueError("Invalid checkpoint position")
            position: Position = (
                coordinate(pos[0]),
                coordinate(pos[1]),
                coordinate(pos[2]),
            )

            quaternion = DEFAULT_TARGET.quaternion
            attitude = first.get("attitude")
            if isinstance(attitude, dict):
                q = attitude.get("quaternion")
                if isinstance(q, list) and len(q) >= 4:
                    quaternion = (
                        coordinate(q[0]),
                        coordinate(q[1]),
                        coordinate(q[2]),
                        coordinate(q[3]),
                    )

            return CheckpointTarget(first_id, position, quaternion)
        except (TypeError, ValueError, OverflowError) as exc:
            rospy.logwarn("Failed to parse checkpoints payload: %s", exc)
            return DEFAULT_TARGET

    def __move_to_checkpoint(self, checkpoint_target: CheckpointTarget) -> bool:
        position = checkpoint_target.position
        quaternion = checkpoint_target.quaternion
        rospy.loginfo(
            "moving to checkpoint_id=%d: x=%.3f y=%.3f z=%.3f qx=%.4f qy=%.4f qz=%.4f qw=%.4f",
            checkpoint_target.checkpoint_id,
            position[0],
            position[1],
            position[2],
            quaternion[0],
            quaternion[1],
            quaternion[2],
            quaternion[3],
        )

        target = PoseStamped()
        target.pose.position.x = position[0]
        target.pose.position.y = position[1]
        target.pose.position.z = position[2]
        target.pose.orientation.x = quaternion[0]
        target.pose.orientation.y = quaternion[1]
        target.pose.orientation.z = quaternion[2]
        target.pose.orientation.w = quaternion[3]

        command_type = CtlStatusType(type=CtlStatusType.MOVE_TO_ABSOLUTE_TARGET)
        goal = CtlCommandGoal(target=target, type=command_type)
        self.__action_active = True
        try:
            self.__command.send_goal(goal)
            while not rospy.is_shutdown():
                if self.__command.wait_for_result(rospy.Duration(0.2)):
                    result: Optional[CtlCommandResult] = self.__command.get_result()
                    rospy.loginfo("move command result: %s", result)
                    return (
                        result is not None
                        and result.type == CtlCommandResult.TERMINATE_SUCCESS
                    )
            if rospy.is_shutdown():
                self.__command.cancel_goal()
                rospy.logwarn("move command cancelled by node shutdown")
            return False
        finally:
            self.__action_active = False

    def __run_user_flow(self, msg: UserLogic) -> None:
        try:
            if not self.__notify_mission_start():
                return

            # USER EDIT AREA: define route planning and game-specific flow here.
            # ***********************************************
            checkpoint_target = self.__resolve_first_checkpoint_target()
            if not self.__move_to_checkpoint(checkpoint_target):
                return
            if not self.__notify_checkpoint_passed(checkpoint_target.checkpoint_id):
                return
            # ***********************************************

            if not rospy.is_shutdown():
                self.__notify_mission_finished()
        except Exception as exc:
            rospy.logerr("user flow failed: %s", exc)

    def __callback_start(self, msg: UserLogic) -> None:
        if self.__started:
            rospy.logwarn("start callback is already processed")
            return
        self.__started = True

        rospy.loginfo("start %s", msg)
        self.__run_user_flow(msg)

    def __stop_processing(
        self, request: StopProcessingUserNodeRequest
    ) -> StopProcessingUserNodeResponse:
        try:
            if self.__action_active:
                self.__command.cancel_goal()
            rospy.loginfo("finish processing")
            return StopProcessingUserNodeResponse(
                result=StopProcessingUserNodeResponse.SUCCESS
            )
        except Exception as exc:
            rospy.logerr("stop processing failed: %s", exc)
            return StopProcessingUserNodeResponse(
                result=StopProcessingUserNodeResponse.ERROR
            )

    def __get_checkpoints(self) -> list[KRPCCheckpoint]:
        """
        Returns formatted checkpoints from the KRPC API.
        """
        rospy.wait_for_service("/mission/get_checkpoints")
        response: CheckPointsResponse = self.__checkpoints()

        if not response.success:
            rospy.logerr(response.message)
            return []

        return json.loads(response.message)["checkpoints"]

    def run(self) -> None:
        rospy.spin()


if __name__ == "__main__":
    UserTemplate().run()
