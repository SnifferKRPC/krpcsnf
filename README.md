# Sniffer — 7th Kibo Robot Programming Challenge

Team Sniffer's autonomous navigation software for JAXA's
Int-Ball2 robot, representing the Philippines in the
7th Kibo Robot Programming Challenge.

## Objectives

- Autonomous checkpoint navigation
- Route planning and optimization
- Position and orientation accuracy
- Mission execution and failure recovery
- Score optimization

## Technology Stack

| Technology | Version |
|---|---|
| Ubuntu | 18.04 |
| ROS | Melodic |
| Python | 3.6.9 |
| Build System | Catkin |
| Simulation | JAXA Web Simulator |

## Project Structure

```text
kibo/
├── bootstrap/
├── catkin_ws/
│   └── src/
│       ├── krpc_api_server/
│       ├── krpc_ib2_msgs/
│       └── krpc_user/
│           ├── launch/
│           ├── scripts/
│           │   └── user_template.py
│           ├── CMakeLists.txt
│           └── package.xml
├── packing.sh
├── .gitignore
└── README.md
```

## Getting Started

Clone the repository inside Ubuntu or WSL2.

```bash
git clone <repository-url> kibo
cd kibo
```

### Development

The main entry point is:

```text
catkin_ws/src/krpc_user/scripts/user_template.py
```

Mission logic is implemented in:

```python
def __run_user_flow(self, msg):
```

Additional Python modules may be developed inside
`krpc_user` for navigation, pathfinding, and other
mission-specific functionality.

### Local ROS Environment

Local ROS installation is optional when using the web
simulator.

For local development with ROS Melodic, source the
environment:

```bash
source /opt/ros/melodic/setup.bash
```

The following additional Int-Ball2 packages are required
for a complete workspace build:

- ib2_msgs
- platform_msgs

If installed in a separate Catkin workspace:

```bash
source ~/kibo_interfaces/devel/setup.bash
```

Build the project:

```bash
cd ~/kibo/catkin_ws
catkin_make -DCATKIN_WHITELIST_PACKAGES=""
source devel/setup.bash
```

## Packaging

From the project root:

```bash
bash packing.sh submission
```

This generates `submission.tar.gz`.

Verify the archive contents:

```bash
tar -tzf submission.tar.gz
```

## Simulation

1. Log in to the JAXA Web Simulator.
2. Navigate to Simulation.
3. Upload the generated archive to an available slot.
4. Start the simulation.
5. Review the score, replay, and execution logs.

Official competition submission is performed separately
through the Results page.

## Development Guidelines

- Keep competition logic inside `krpc_user`.
- Maintain Python 3.6 compatibility.
- Keep navigation algorithms independent of ROS where practical.
- Preserve required mission lifecycle interfaces.
- Test algorithms locally before running simulations.

## Competition Restrictions

In accordance with JAXA's sample source instructions:

- Do not modify `krpc_api_server`.
- Do not modify `krpc_ib2_msgs`.
- Do not change package names in `CMakeLists.txt` or `package.xml`.
- Do not rename the launch file.
- Preserve statements marked `DO NOT REMOVE`.

## Roadmap

- [x] Set up development environment
- [x] Resolve ROS message dependencies
- [ ] Establish baseline simulation
- [ ] Analyze checkpoint data
- [ ] Implement multiple checkpoint navigation
- [ ] Implement route planning
- [ ] Implement failure recovery
- [ ] Optimize mission performance
- [ ] Complete competition submission

## Resources

- [Kibo-RPC Official Website](https://jaxa.krpc.jp/)
- [Web Simulator](https://jaxa.krpc.jp/simulation)
- [Programming Manual](https://jaxa.krpc.jp/files/pg/ProgrammingManual.pdf)
- [Competition Rulebook](https://jaxa.krpc.jp/files/pg/7thKibo-RPC_Rulebook.pdf)
- [Int-Ball2 Simulator](https://github.com/jaxa/int-ball2_simulator/tree/melodic)
