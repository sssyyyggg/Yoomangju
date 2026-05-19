import { useNavigate } from 'react-router-dom';
import errorImage from '@/assets/images/404_error.webp';
import { Button } from '@/shared/components/common';

export default function NotFoundPage() {
  const navigate = useNavigate();

  return (
    <div className="flex flex-col items-center justify-center min-h-[calc(100vh-80px)] px-4">
      <div className="flex flex-col items-center max-w-[400px] w-full gap-[30px] mt-[-60px]">
        {/* 에러 이미지 */}
        <img 
          src={errorImage} 
          alt="404 Not Found" 
          className="w-[240px] h-auto object-contain opacity-95 drop-shadow-lg"
        />
        
        {/* 안내 문구 */}
        <div className="text-center flex flex-col gap-3">
          <h1 className="text-[26px] font-bold text-[#3a2010] tracking-tight">
            페이지를 찾을 수 없습니다
          </h1>
          <p className="text-[15px] text-[#7a5a30] leading-relaxed">
            요청하신 페이지가 사라졌거나, <br className="hidden sm:block" />
            잘못된 경로로 접근하셨습니다.
          </p>
        </div>

        {/* 메인으로 가기 버튼 */}
        <Button 
          type="button"
          variant="fill" 
          color="primary" 
          onClick={() => navigate('/')}
          htmlStyle={{
            width: '100%',
            height: '52px',
            fontSize: '16px',
            fontWeight: 700,
            background: 'linear-gradient(135deg, #C4956A, #a07040)',
            boxShadow: '0 4px 14px rgba(196,149,106,0.25)',
            marginTop: '10px'
          }}
        >
          메인 화면으로 돌아가기
        </Button>
      </div>
    </div>
  );
}