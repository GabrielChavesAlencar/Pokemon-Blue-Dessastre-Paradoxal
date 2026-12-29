# Runtime loader candidate, inactive until native pair PASS + guarded deploy.
module MapIDGalarPairedBoot
  extend self
  def activate!
    return true if defined?(MapIDGalarPairedTrainers) && MapIDGalarPairedTrainers.ready?
    return false if @busy || !defined?(MapIDGalarSecondGym) || !defined?(MapIDGalarFourthGym) ||
      !MapIDGalarSecondGym.ready? || !MapIDGalarFourthGym.ready?
    @busy=true
    begin
      file="Data/blue-galar-paired-trainers/MapIDGalarPairedTrainers.rb"
      raise "paired source SHA mismatch" unless File.file?(file) && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(file))=="96dae38853091d7af5b622deb3dab9380aeef2d349ce1d053f43d021cbafb55c"
      load file unless defined?(MapIDGalarPairedTrainers)
      raise "paired install refused" unless MapIDGalarPairedTrainers.install!
      Paldea02.note("MAPID_GALAR_PAIRED_READY 2 source fixed double groups") if defined?(Paldea02)
      true
    rescue StandardError,ScriptError=>e
      Paldea02.note("MAPID_GALAR_PAIRED_REFUSED #{e.class}: #{e.message}") if defined?(Paldea02)
      false
    ensure
      @busy=false
    end
  end
  module Boot
    def note(msg)
      r=super
      MapIDGalarPairedBoot.activate! if msg.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarPairedBoot::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarPairedBoot::Boot)
