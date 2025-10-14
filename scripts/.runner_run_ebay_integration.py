import asyncio
from dotenv import load_dotenv


def main() -> int:
    load_dotenv('.env')
    import tests.test_ebay_production_integration as suite
    return asyncio.run(suite.main())


if __name__ == '__main__':
    raise SystemExit(main())

