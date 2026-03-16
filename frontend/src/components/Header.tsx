import { useState } from "react";
import { Dialog, DialogContent, DialogTitle, DialogDescription } from "./ui/dialog";
import { Gift } from "lucide-react";
import qrCodeImage from "figma:asset/7e9d8fb7b8ce11f59878df760efe2e785136d0ee.png";
import { HealthCheck } from "./HealthCheck";

export function Header() {
  const [showQRCode, setShowQRCode] = useState(false);

  return (
    <>
      <header className="p-6 mb-3 relative" style={{ border: 'none' }}>
        <div className="relative flex items-center justify-between">
          {/* Left side - empty for balance */}
          <div className="w-48"></div>
          
          {/* Center - Title and Author on same line */}
          <div className="text-center flex-1">
            <h1 className="text-4xl font-bold tracking-wide" style={{ fontFamily: '"Space Grotesk", system-ui, sans-serif' }}>
              <span className="bg-gradient-to-r from-blue-400 via-purple-400 to-cyan-400 bg-clip-text text-transparent drop-shadow-lg font-bold text-[32px] font-[Rubik_Dirt]">多模态RAG检索系统</span> 
              <span className="text-lg text-muted-foreground/80 tracking-wider font-light" style={{ fontFamily: '"Space Grotesk", system-ui, sans-serif' }}>by </span>
              <span className="text-lg text-gradient-gold font-semibold tracking-wider" style={{ fontFamily: '"Space Grotesk", system-ui, sans-serif' }}>九天Hector</span>
            </h1>
          </div>

          {/* Right side - Tutorial button and health check */}
          <div className="w-48 flex justify-end items-center gap-3">
            <HealthCheck />
            <button
              onClick={() => setShowQRCode(true)}
              className="group relative overflow-hidden bg-gradient-to-r from-emerald-500 via-green-500 to-teal-500 hover:from-emerald-600 hover:via-green-600 hover:to-teal-600 text-white border-0 shadow-lg hover:shadow-xl hover:shadow-emerald-500/25 transition-colors transition-shadow duration-300 rounded-full px-8 py-3 text-sm font-medium cursor-pointer transform-none hover:transform-none active:transform-none min-w-max"
            >
              {/* Animated background overlay */}
              <div className="absolute inset-0 bg-gradient-to-r from-white/20 via-transparent to-white/20 translate-x-[-100%] group-hover:translate-x-[100%] transition-transform duration-700 ease-out"></div>
              
              {/* Button content */}
              <div className="relative flex items-center gap-2">
                <Gift className="w-4 h-4 group-hover:rotate-12 transition-transform duration-300" />
                <span className="whitespace-nowrap">点击领取教程&源码</span>
              </div>
              
              {/* Glow effect */}
              <div className="absolute inset-0 rounded-full bg-gradient-to-r from-emerald-500/50 to-teal-500/50 blur-lg opacity-0 group-hover:opacity-100 transition-opacity duration-300 -z-10"></div>
            </button>
          </div>
        </div>
      </header>

      {/* QR Code Dialog */}
      <Dialog open={showQRCode} onOpenChange={setShowQRCode}>
        <DialogContent className="sm:max-w-md p-0 bg-slate-900/95 border-slate-700/50 shadow-2xl">
          {/* Accessible title and description */}
          <DialogTitle className="text-xl font-semibold text-white flex items-center gap-3 justify-center p-6 pb-4">
            <div className="p-2 rounded-lg bg-emerald-500/15 border border-emerald-500/30">
              <Gift className="w-5 h-5 text-emerald-400" />
            </div>
            教程&源码领取
          </DialogTitle>
          
          <DialogDescription className="sr-only">
            扫描二维码获取完整的多模态RAG系统教程和源代码
          </DialogDescription>
          
          <div className="flex flex-col items-center space-y-6 px-6 pb-6">
            {/* QR Code Image */}
            <div className="relative p-6 bg-white rounded-2xl shadow-lg">
              <img 
                src={qrCodeImage} 
                alt="教程源码二维码" 
                className="w-48 h-48 object-contain"
              />
              {/* QR Code border glow */}
              <div className="absolute inset-0 rounded-2xl bg-gradient-to-r from-emerald-500/20 to-teal-500/20 blur-sm -z-10"></div>
            </div>
            
            {/* Instructions */}
            <div className="text-center space-y-3">
              <h3 className="text-xl font-semibold text-white">扫码领取教程&源码</h3>
              <p className="text-base text-slate-300 max-w-xs leading-relaxed">
                扫描上方二维码，获取完整的多模态RAG系统教程和源代码
              </p>
            </div>

            {/* Decorative elements */}
            <div className="flex items-center gap-3 text-sm text-slate-400">
              <div className="w-12 h-px bg-gradient-to-r from-transparent to-slate-600"></div>
              <span className="font-medium">免费获取</span>
              <div className="w-12 h-px bg-gradient-to-l from-transparent to-slate-600"></div>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </>
  );
}