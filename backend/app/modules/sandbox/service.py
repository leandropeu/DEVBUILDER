import asyncio
from uuid import uuid4

from app.core.config import settings
from app.modules.sandbox.schemas import SandboxResult


class SandboxExecutionError(RuntimeError):
    pass


class DockerSandbox:
    async def run_python(self, code: str, timeout_seconds: int | None = None) -> SandboxResult:
        timeout = timeout_seconds or settings.sandbox_timeout_seconds
        container_name = f"devbuilder-sandbox-{uuid4().hex[:12]}"
        command = [
            "docker",
            "run",
            "--rm",
            "--name",
            container_name,
            "--network",
            "none",
            "--memory",
            settings.sandbox_memory_limit,
            "--cpus",
            settings.sandbox_cpu_limit,
            "--pids-limit",
            "128",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            settings.sandbox_image,
            "python",
            "-c",
            code,
        ]

        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        try:
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
            return SandboxResult(
                exit_code=process.returncode or 0,
                stdout=stdout.decode("utf-8", errors="replace"),
                stderr=stderr.decode("utf-8", errors="replace"),
            )
        except asyncio.TimeoutError:
            process.kill()
            await process.communicate()
            await self._kill_container(container_name)
            return SandboxResult(exit_code=124, stdout="", stderr="Execution timed out", timed_out=True)

    async def _kill_container(self, container_name: str) -> None:
        process = await asyncio.create_subprocess_exec(
            "docker",
            "kill",
            container_name,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await process.communicate()


docker_sandbox = DockerSandbox()
