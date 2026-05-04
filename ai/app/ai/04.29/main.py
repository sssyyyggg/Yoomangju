"""2026-04-29 CLI 프로토타입 수동 테스트 진입점."""

from rag import SoolChatSession
from engine import SoolMasterEngine

def main_v1():
    engine = SoolMasterEngine()
    session = SoolChatSession()

    while True:
        user_input = input("\n[v1] 질문: ").strip()
        if user_input.lower() in ["exit", "quit", "종료"]:
            break
        # v1은 단일 반환 또는 구버전 로직일 수 있음
        answer = engine.handle_request(session, user_input)
        print("\n답변:")
        print(answer)
if __name__ == "__main__":
     main_v1() 

