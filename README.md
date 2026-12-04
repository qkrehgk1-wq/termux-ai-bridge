# Termux AI Bridge

안 쓰는 안드로이드폰에서 **상태·디스크·기기 가동시간을 조회**하는 읽기 전용 도구입니다. PC나 같은 사설망의 AI 비서가 전용 SSH 키로 연결하면, 폰은 정해진 작업의 결과만 JSON으로 돌려줍니다. 공개 터널, HTTP 서버, 임의 셸 실행, 자동매매는 없습니다.

| 명령 | 결과 |
| --- | --- |
| `health` | 브리지 상태와 버전 |
| `disk` | 브리지가 설치된 저장소의 전체·가용 용량(바이트) |
| `uptime` | 기기를 부팅한 뒤 지난 시간(초). 브리지 실행시간이 아님 |

**0.2.0 개발자용 미리보기.** Linux에서 실제 SSH 연결을 검증했습니다. Android 실기기, Tailscale 외부망, 24시간 운영은 아직 검증하지 않았습니다. 앱 자체에 ChatGPT·Claude 연결이나 자동 재시작은 포함되지 않습니다.

## 1. PC에서 전용 키 만들기

Windows PowerShell에서는 아래처럼 입력합니다. 필요하면 문구를 따라 키 보호용 암호를 정하고, 자동화에서는 가능한 경우 로컬 SSH 에이전트를 사용하세요.

```powershell
ssh-keygen -t ed25519 -f "$HOME/.ssh/termux-bridge-ed25519" -C termux-bridge
```

생성된 파일 중 **`termux-bridge-ed25519.pub`만** 신뢰하는 방법으로 공기계에 옮겨 Termux 홈에 `client.pub`로 둡니다. 확장자 없는 개인키는 PC에만 보관하고, 채팅이나 GitHub에 보내지 마세요.

## 사용하는 사람마다 입력할 값

| 값 | 어디서 확인하나요? |
| --- | --- |
| SSH 공개키 | 각 사용자가 자기 PC에서 새로 생성한 `client.pub` |
| 폰 주소 | 자기 폰의 Wi-Fi 상세 화면 또는 Tailscale 앱의 IPv4 |
| Termux 사용자명 | 자기 폰의 Termux에서 실행한 `whoami` 결과 |
| 호스트 키 지문 | 자기 폰에서 설치가 끝날 때 표시되는 지문 |

다른 사람의 값은 복사하지 마세요. 아래 IP와 사용자명은 예시입니다. 실제 키·주소·설정은 각 기기에만 저장되며, 배포 파일에는 포함하지 않습니다.

## 2. 공기계에서 설치하고 서버 켜기

[공식 Termux 설치 안내](https://github.com/termux/termux-app#installation)를 따르세요. 우선 PC와 공기계를 같은 신뢰할 수 있는 Wi-Fi에 연결하고, 폰 Wi-Fi 상세 화면에서 폰의 IPv4를 확인합니다.

프로젝트 ZIP을 받았다면 풀고 Termux에서 폴더를 여세요. Git으로 받으려면 자신이 사용하려는 저장소 페이지에서 **Code → HTTPS 주소 복사** 후, Termux에서 `pkg install git`을 하고 `git clone "복사한 HTTPS 주소" termux-ai-bridge`를 실행하세요. 아래 명령은 압축을 푼 폴더 또는 복제한 폴더 안에서 실행합니다.

```sh
pkg update
pkg install python openssh coreutils
python setup.py --bind 192.168.1.50 --public-key "$HOME/client.pub"
whoami
sshd -D -e -f "$HOME/.termux-ai-bridge/sshd_config"
```

`192.168.1.50`은 예시입니다. **폰의 실제 사설 IPv4 한 개**로 바꾸세요. 설치는 전용 SSH 설정과 호스트 키를 만들고 지문을 보여주며, 서버는 마지막 명령에서만 켜집니다. 기존 Termux SSH 설정과 키는 건드리지 않습니다. 서버를 끄려면 그 화면에서 `Ctrl+C`를 누릅니다.

## 3. PC에서 연결 확인하기

아래에서 `TERMUX_USER`는 폰의 `whoami` 결과로, IP는 사용한 폰 주소로 바꾸세요. 처음 연결할 때는 **PC에 표시되는 호스트 키 지문이 폰에 표시된 지문과 같은지** 비교한 뒤 승인합니다. 자동화 전에 지문을 등록하고 호스트 키 확인은 끄지 마세요.

```powershell
ssh -T -o IdentitiesOnly=yes -o ConnectTimeout=5 -i "$HOME/.ssh/termux-bridge-ed25519" -p 8023 TERMUX_USER@192.168.1.50 health
```

`{"ok":true,"job":"health","result":{"status":"ok","version":"0.2.0"}}`가 나오면 연결된 겁니다. 끝의 `health`를 `disk`나 `uptime`으로 바꿔 써보세요. `uptime`의 기기 자료를 읽을 수 없으면 값을 지어내지 않고 `job_unavailable`을 돌려줍니다. AI 도구로 연결할 땐 이 세 명령을 각각 고정된 기능으로 등록하고, 모델이 주소·경로·명령 문자열을 직접 고르게 하지 마세요.

## 집 Wi-Fi 밖에서: Tailscale 선택 사항

PC와 폰을 [같은 Tailscale 사설망](https://tailscale.com/docs/install/android)에 연결합니다. Android 쪽에서 들어오는 연결을 허용하고, [접근 정책](https://tailscale.com/docs/features/access-control)에서 필요한 PC만 폰의 **TCP 8023**에 연결되도록 제한하세요. 기존에 넓게 열려 있는 규칙이 있다면 함께 점검하세요.

- 새 설치라면 `--bind`에 폰의 Tailscale IPv4를 넣습니다. 아래의 `100.64.23.45`는 예시입니다. 기존 설치면 먼저 서버를 중지하고 전용 `sshd_config`의 `ListenAddress`만 폰의 Tailscale 주소로 바꾼 후 `sshd -t -f "$HOME/.termux-ai-bridge/sshd_config"`로 점검하세요.
- PC 명령의 목적지 주소도 바꿉니다. 이 경로에서 쓰는 것은 Termux의 일반 OpenSSH입니다. 별도 'Tailscale SSH' 기능은 필요하지 않습니다. 새 주소에서 처음 접속하면 지문을 다시 비교하세요.
- 주소에 바인딩되지 않거나 연결이 실패한다면 Android의 VPN 상태와 접근 정책을 점검하세요. 검증 전에는 기존 Wi-Fi 구성을 사용하고, `0.0.0.0` 바인딩이나 공유기 포트포워딩으로 우회하지 마세요.

```powershell
ssh -T -o IdentitiesOnly=yes -o ConnectTimeout=5 -i "$HOME/.ssh/termux-bridge-ed25519" -p 8023 TERMUX_USER@100.64.23.45 health
```

## 절전·복구·업데이트

- **절전:** 오래 켜 둘 때만 Termux의 [`termux-wake-lock`](https://github.com/termux/termux-tools/blob/master/doc/termux.1.md.in)을 시험하고 종료 후 `termux-wake-unlock`으로 해제하세요. 배터리 소모가 늘고 [Android Doze](https://developer.android.com/training/monitoring-device-state/doze-standby)의 네트워크 제한이나 제조사 프로세스 종료를 막는다고 보장하지 않습니다. Termux 배터리 최적화 설정을 검토하고, 화면을 끈 상태와 재부팅 후 직접 확인하세요.
- **설치 실패:** 처리 가능한 오류가 나면 이번 시도에서 만든 파일만 정리합니다. 오류를 해결한 뒤 설치를 다시 실행하세요. 강제 종료 등으로 폴더가 남으면 먼저 기존에 동작하던 설치인지 확인합니다. 새로 실패한 설치가 맞고 서버도 중지된 상태라면 폴더를 백업 이름으로 옮긴 뒤 다시 설치하세요. 백업 이름이 이미 있다면 다른 이름을 골라 덮어쓰지 마세요. 폴더에는 호스트 개인키가 있으므로 백업을 다른 사람에게 보내면 안 됩니다.
- **0.1.0에서 업데이트:** 기존 브리지 서버를 중지하고 저장소를 업데이트한 뒤 `install -m 600 runner.py "$HOME/.termux-ai-bridge/runner.py"`로 실행기만 교체하세요. 이후 서버를 다시 켜고 `health`로 버전을 확인하세요. 기존 설정과 SSH 키를 유지하므로 설치를 다시 돌릴 필요는 없습니다.
- **키 분실:** 서버를 멈추고 전용 허용 키를 폐기·교체한 뒤 다시 켜세요. 예전 공개 HTTP 버전을 사용 중이라면 공개 터널을 먼저 종료하고, 노출됐거나 재사용한 토큰은 폐기하세요.

테스트: `python -m unittest discover -s tests -v`. [검증 범위](VERIFICATION.md) · [보안 제보](SECURITY.md) · [0BSD 라이선스](LICENSE)
