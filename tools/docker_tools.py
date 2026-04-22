import subprocess
from pathlib import Path


def run_tests_in_sandbox(repo_path: str, timeout: int = 300,
                          test_path: str = "tests/") -> dict:
    """
    Run pytest inside a Docker sandbox on the given repo.
    test_path can be a specific test file or directory.
    """
    abs_path = str(Path(repo_path).resolve())
    docker_path = abs_path.replace("\\", "/")
    if len(docker_path) > 1 and docker_path[1] == ":":
        drive = docker_path[0].lower()
        docker_path = f"/{drive}/{docker_path[3:]}"

    print(f"[Docker] Mounting: {abs_path}")
    print(f"[Docker] Running: pytest {test_path}")

    command = [
        "docker", "run", "--rm",
        "-v", f"{docker_path}:/repo",
        "swe-sandbox",
        "bash", "-c",
        f"pip install -e '/repo[async]' --quiet 2>&1 | tail -1 && "
        f"python -m pytest {test_path} -x -q --tb=short "
        f"--timeout=60 2>&1"
    ]

    print(f"[Docker] Running pytest...")

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        output = result.stdout + result.stderr
        output = output.strip()
        passed = result.returncode == 0
        print(f"[Docker] Tests {'PASSED' if passed else 'FAILED'}")
        print(f"[Docker] Return code: {result.returncode}")
        return {
            "passed": passed,
            "output": output[:4000],
            "failure_message": None if passed else extract_failure(output),
            "return_code": result.returncode
        }
    except subprocess.TimeoutExpired:
        print(f"[Docker] TIMEOUT after {timeout} seconds")
        return {
            "passed": False,
            "output": f"Tests timed out after {timeout} seconds.",
            "failure_message": "Test execution timed out.",
            "return_code": -1
        }
    except Exception as e:
        print(f"[Docker] ERROR: {e}")
        return {
            "passed": False,
            "output": str(e),
            "failure_message": str(e),
            "return_code": -1
        }


def extract_failure(output: str) -> str:
    """
    Pull out the most relevant failure lines from pytest output.
    Looks for FAILED, ERROR, AssertionError, and similar markers.
    """
    lines = output.split("\n")
    relevant = []

    failure_keywords = [
        "FAILED", "ERROR", "AssertionError",
        "TypeError", "AttributeError", "ValueError",
        "ImportError", "ModuleNotFoundError",
        "short test summary"
    ]

    for i, line in enumerate(lines):
        if any(k in line for k in failure_keywords):
            # Grab a few lines of context around the failure
            start = max(0, i - 2)
            end = min(len(lines), i + 6)
            relevant.extend(lines[start:end])
            relevant.append("---")

    if relevant:
        return "\n".join(relevant[:50])

    # Fallback — return the last 500 chars which usually has the summary
    return output[-500:] if len(output) > 500 else output


def verify_docker_available() -> bool:
    """
    Quick check that Docker is installed and running.
    Call this at startup to give a clear error early.
    """
    try:
        result = subprocess.run(
            ["docker", "ps"],
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.returncode == 0
    except Exception:
        return False