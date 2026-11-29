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
      map = Marshal.load(File.binread(File.join(root,"#{label}.rxdata")))
      unless map.is_a?(RPG::Map) && map.width==w && map.height==h &&
             map.tileset_id==old.tileset_id && map.events.empty? && map.encounter_list.empty? &&
             map.data.xsize==w && map.data.ysize==h && map.data.zsize==3 &&
             map.data[cell[0],cell[1],0]==cell[2]
        raise "invalid native Kalos draft #{label}"
      end
    end
    File.write(File.join(root,"native-proof.txt"),"KALOS_KA02_ANONYMOUS_NATIVE_LOAD_OK:3")
  end
  def self.run_links
    root = File.realpath(ENV.fetch("KALOS_NATIVE_DRAFTS"))
    raise "Kalos fixture: invalid private namespace" unless File.basename(root)=="kalos-native-drafts"
    lines = File.readlines(File.join(root,"transfer-fixture.csv"),chomp:true)
    rows = lines.map { |line| line.split(",").map { |v| Integer(v,10) } }
    expected = [[98001,98002],[98002,98001],[98002,98003],[98003,98002]]
    raise "Kalos fixture: invalid links" unless rows.size==4 && rows.all? { |row| row.size==7 } &&
      rows.map { |row| [row[0],row[4]] }.sort==expected
    SaveData.initialize_bootup_values
    raise "Kalos fixture: could not select neutral start" unless BlueRegionStart.request_initial("DECADES")
    Game.start_new
    $game_system.encounter_disabled=true
    rows.each do |map,id,x,y,dest,dx,dy|
      leg = {"from_map"=>map,"to_map"=>dest,"event_id"=>id,"to_xy"=>[dx,dy]}
      KantoK03ENativeCheck.door!(leg,[x,y],settle_motion:true)
      raise "Kalos fixture: native landing changed" unless $game_map.map_id==dest &&
          [$game_player.x,$game_player.y]==[dx,dy]
      File.open(File.join(root,"transfer-trace.txt"),"a") { |f| f.puts("KALOS_FIXTURE_TRANSFER_OK:#{map}:#{dest}") }
    end
    $map_factory.setup(98003)
    raise "Kalos fixture: disabled route must not have an event" if
      $game_map.events.values.any? { |event| [event.x,event.y]==[14,13] }
    File.write(File.join(root,"link-proof.txt"),"KALOS_KA02_FOUR_NATIVE_TRANSFERS_OK:4")
  end

end
