# Verified Galar pending story continuation; no QA files or save writes.
module MapIDGalarPending25Boot
  PINS={"Data/blue-galar-pending25/Pending25Teams-CANDIDATE.rb"=>"4fc5ef50beae04f8e83b91b9251fa81a8144a87800ceba5ab3bf0a4f5d4f9339","Data/blue-galar-pending25/MapIDGalarPendingStory-CANDIDATE.rb"=>"eabab900d5ea15f1f56e8e45cf4b07521179f94f31a77cf8365e1ec9246bcae3","Data/blue-galar-pending25/MapIDGalarPendingChloe-CANDIDATE.rb"=>"ff57e85a36791332801a14d87b3b8b36dfe9c18491555519791282970103cd67"}.freeze
  def self.activate
    return if @done
    raise "Pending25 assets mismatch" unless PINS.all?{|p,h|File.file?(p) && !File.symlink?(p) && MapIDPaldeaEventFixes.sha256_file(p)==h}
    PINS.keys.each{|p|load File.join(File.realpath("."),p)}
    MapIDGalarPendingStory.activate!
    MapIDGalarPendingChloe.activate!
    @done=true
    Paldea02.note("MAPID_GALAR_PENDING25_READY")
  end
  module Boot
    def note(s)
      r=super
      MapIDGalarPending25Boot.activate if s.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarPending25Boot::Boot)
