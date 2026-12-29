# Authenticated legacy Yell roster, production loader after verified source QA.
module MapIDGalarYellExactBoot
 extend self
 def activate!
  return true if defined?(MapIDGalarYellExactRoster) && MapIDGalarYellExactRoster.ready?
  return false if @busy || !defined?(MapIDGalarSecondGym) || !defined?(MapIDGalarFirstGym) || !MapIDGalarSecondGym.ready? || !MapIDGalarFirstGym.ready?
  @busy=true
  begin
   p="Data/blue-galar-yell-exact/YellSourceData.rb";raise "Yell source SHA mismatch" unless File.file?(p) && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(p))=="1e63fbe44612e9c0bb515bac710b55af094444a9e2c68825b763a0ec6bcfd1d9";load p
   p="Data/blue-galar-yell-exact/MapIDGalarYellExactRoster.rb";raise "Yell source SHA mismatch" unless File.file?(p) && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(p))=="3f238a9a9b45599182ca71d0a6e63f8ce9a7afd89054ad5f2dfb8982ee68f4d2";load p
   raise "Yell scoped install refused" unless MapIDGalarYellExactRoster.install!
   Paldea02.note("MAPID_GALAR_YELL_EXACT_READY four source singles") if defined?(Paldea02)
   true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_YELL_EXACT_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02)
   false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(s)
   r=super;MapIDGalarYellExactBoot.activate! if s.to_s.start_with?("PALDEA_FASTBOOT_FINISH");r
  end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarYellExactBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarYellExactBoot::Hook)
