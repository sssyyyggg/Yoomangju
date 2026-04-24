import React, { useRef, useEffect, useState } from 'react';

export interface SimilarLiquor {
  id: string;
  name: string;
  similarity: number;
  keyword: string;
  reason?: string;
}

interface SimilarLiquorMindMapProps {
  currentLiquorName: string;
  similarLiquors: SimilarLiquor[];
  onNodeClick?: (liquor: SimilarLiquor) => void;
}

const SimilarLiquorMindMap: React.FC<SimilarLiquorMindMapProps> = ({
  currentLiquorName,
  similarLiquors,
  onNodeClick,
}) => {
  // Use state to track the vertical positions of nodes to draw SVG lines accurately
  const containerRef = useRef<HTMLDivElement>(null);
  const leftNodeRef = useRef<HTMLDivElement>(null);
  const rightNodesRef = useRef<Array<HTMLDivElement | null>>([]);
  const [svgHeight, setSvgHeight] = useState<number>(0);
  const [svgWidth, setSvgWidth] = useState<number>(0);
  const [linePaths, setLinePaths] = useState<string[]>([]);

  useEffect(() => {
    const updateLines = () => {
      if (!containerRef.current || !leftNodeRef.current || rightNodesRef.current.length === 0) return;

      const containerRect = containerRef.current.getBoundingClientRect();
      const leftRect = leftNodeRef.current.getBoundingClientRect();
      
      setSvgHeight(containerRect.height);
      setSvgWidth(containerRect.width);

      // Left node connection point (right middle of the main node)
      const startX = 0; // Relative to SVG container (which is in the middle)
      const startY = leftRect.top - containerRect.top + leftRect.height / 2;

      const newPaths: string[] = [];

      rightNodesRef.current.forEach((rightNode) => {
        if (!rightNode) return;
        const rightRect = rightNode.getBoundingClientRect();
        
        // Right node connection point (left middle of the similar node)
        const endX = containerRect.width; 
        const endY = rightRect.top - containerRect.top + rightRect.height / 2;

        // Create a bezier curve
        const controlX1 = startX + (endX - startX) * 0.5;
        const controlX2 = startX + (endX - startX) * 0.5;

        newPaths.push(`M ${startX} ${startY} C ${controlX1} ${startY}, ${controlX2} ${endY}, ${endX} ${endY}`);
      });

      setLinePaths(newPaths);
    };

    updateLines();
    window.addEventListener('resize', updateLines);
    
    // Quick timeout to ensure layout is complete
    const timeout = setTimeout(updateLines, 50);
    
    return () => {
      window.removeEventListener('resize', updateLines);
      clearTimeout(timeout);
    };
  }, [similarLiquors, currentLiquorName]);

  return (
    <div style={{
      background: '#fffdf7',
      border: '1px solid #f0e0c8',
      borderRadius: '14px',
      padding: '20px 24px',
      display: 'flex',
      flexDirection: 'column',
      gap: '20px',
    }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        <span style={{ fontSize: '16px' }}>🔗</span>
        <span style={{ fontSize: '14px', fontWeight: 700, color: '#5c3d1e' }}>유사 전통주</span>
        <span style={{ fontSize: '11px', color: '#b89a78', marginLeft: 'auto', background: '#fcf8f2', padding: '4px 8px', borderRadius: '6px' }}>AI 기반 추천</span>
      </div>

      <div style={{ display: 'flex', alignItems: 'stretch', minHeight: '160px', position: 'relative' }}>
        
        {/* Left Column: Main Node */}
        <div style={{ flex: '0 0 auto', display: 'flex', alignItems: 'center', zIndex: 1 }}>
          <div 
            ref={leftNodeRef}
            style={{
              padding: '12px 18px',
              background: 'linear-gradient(135deg, #c4956a 0%, #b08257 100%)',
              color: 'white',
              borderRadius: '12px',
              fontWeight: 800,
              fontSize: '15px',
              boxShadow: '0 4px 12px rgba(196, 149, 106, 0.3)',
              border: '1px solid #a3764d',
              position: 'relative',
            }}
          >
            {currentLiquorName}
            {/* Small connection dot */}
            <div style={{ position: 'absolute', right: '-4px', top: '50%', transform: 'translateY(-50%)', width: '8px', height: '8px', background: '#e0c8b0', borderRadius: '50%', border: '2px solid #fff' }} />
          </div>
        </div>

        {/* Middle Column: SVG Canvas */}
        <div 
          ref={containerRef} 
          style={{ flex: '1 1 auto', position: 'relative', minWidth: '40px' }}
        >
          <svg style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }}>
            {linePaths.map((path, index) => (
              <path
                key={index}
                d={path}
                stroke="#eadbc7"
                strokeWidth="2"
                fill="none"
                strokeDasharray="4 4"
              />
            ))}
          </svg>
        </div>

        {/* Right Column: Similar Nodes */}
        <div style={{ flex: '0 0 auto', display: 'flex', flexDirection: 'column', gap: '12px', justifyContent: 'center', zIndex: 1 }}>
          {similarLiquors.map((liquor, index) => (
            <div 
              key={liquor.id}
              ref={el => { rightNodesRef.current[index] = el; }}
              onClick={() => onNodeClick?.(liquor)}
              style={{
                padding: '10px 16px',
                background: '#fff',
                border: '1px solid #f0e0c8',
                borderRadius: '12px',
                boxShadow: '0 2px 8px rgba(0,0,0,0.02)',
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                cursor: onNodeClick ? 'pointer' : 'default',
                transition: 'all 0.2s ease',
                position: 'relative',
              }}
              onMouseEnter={(e) => {
                if (onNodeClick) {
                  e.currentTarget.style.transform = 'translateY(-2px)';
                  e.currentTarget.style.boxShadow = '0 4px 12px rgba(196, 149, 106, 0.15)';
                  e.currentTarget.style.borderColor = '#c4956a';
                }
              }}
              onMouseLeave={(e) => {
                if (onNodeClick) {
                  e.currentTarget.style.transform = 'translateY(0)';
                  e.currentTarget.style.boxShadow = '0 2px 8px rgba(0,0,0,0.02)';
                  e.currentTarget.style.borderColor = '#f0e0c8';
                }
              }}
            >
              {/* Small connection dot */}
              <div style={{ position: 'absolute', left: '-4px', top: '50%', transform: 'translateY(-50%)', width: '8px', height: '8px', background: '#e0c8b0', borderRadius: '50%', border: '2px solid #fff' }} />
              
              <div style={{ display: 'flex', flexDirection: 'column', gap: '2px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                  <span style={{ fontSize: '14px', fontWeight: 700, color: '#3a2010' }}>{liquor.name}</span>
                  <span style={{ fontSize: '10px', background: '#f5efeb', color: '#9a7a55', padding: '2px 6px', borderRadius: '4px', fontWeight: 600 }}>{liquor.similarity}% 일치</span>
                </div>
                <div style={{ fontSize: '11px', color: '#8a6a45' }}>
                  {liquor.keyword} {liquor.reason && <span style={{ opacity: 0.7 }}>· {liquor.reason}</span>}
                </div>
              </div>
            </div>
          ))}
        </div>

      </div>
    </div>
  );
};

export default SimilarLiquorMindMap;
