from contextlib import asynccontextmanager

from pymidscene.test import Node, TestProject


@asynccontextmanager
async def counter_file(path):
    yield {"count": 0}


async def add(params, resource):
    resource["count"] += params["value"]
    return {"data": resource["count"]}


async def check(params, resource):
    if str(resource["count"]) != params["expected"]:
        raise ValueError(f"unexpected count: {resource['count']}")
    return {"data": resource["count"]}


project = TestProject(
    nodes={"counter.add": Node(add), "counter.check": Node(check, "expected")},
    variables={"step": 2},
    file_setup=counter_file,
)
