# Runs only in the temporary CI copy. No gameplay transfer is authorized here.
module KalosDetachedMapsQA
  CONFIG = {
    "QUARTO" => [9,6,7,[2,1,760]],
    "TERREO" => [11,7,7,[3,1,1287]],
    "VANIVILLE" => [19,14,5,[14,13,401]]
  }.freeze
  def self.run
    root = File.realpath(ENV.fetch("KALOS_NATIVE_DRAFTS"))
    raise "invalid QA directory" unless File.basename(root) == "kalos-native-drafts"
    data = File.binread("Data/blue-kanto-install.json")
    index = data.match(/"maps"\s*:\s*\{([^}]*)\}/m)[1]
    CONFIG.each do |label, (w,h,role,cell)|
      map_id = index.match(/"#{role}"\s*:\s*(\d+)/)[1].to_i
      old = load_data(format("Data/Map%03d.rxdata",map_id))
      map = load_data(File.join(root,"#{label}.rxdata"))
      unless map.is_a?(RPG::Map) && map.width==w && map.height==h &&
             map.tileset_id==old.tileset_id && map.events.empty? && map.encounter_list.empty? &&
             map.data.xsize==w && map.data.ysize==h && map.data.zsize==3 &&
             map.data[cell[0],cell[1],0]==cell[2]
        raise "invalid native Kalos draft #{label}"
      end
    end
    File.write(File.join(root,"native-proof.txt"),"KALOS_KA02_ANONYMOUS_NATIVE_LOAD_OK:3")
  end
end
