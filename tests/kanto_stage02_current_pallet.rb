# Current product control proof. No human/tested-bar claim.
module KantoWalkingCurrent
  C = KantoNativeCheck
  N = KantoK05CityNativeCheck
  def self.require!(value, reason)
    raise "Kanto stage 02 QA: #{reason}" unless value
    value
  end

  def self.leg(from,to)
    $map_factory.setup(from)
    matches = $game_map.events.values.filter_map do |event|
      next if event.trigger != 1
      transfer = event.list.find { |op| op.code==201 && op.parameters[0]==0 && op.parameters[1]==to }
      [event.id,transfer.parameters[2,2]] if transfer
    end
    require!(matches.size==1,"expected one Player Touch leg #{from}->#{to}")
    matches.first
  end

  def self.run
    puts "KANTO_STAGE02_INIT"
    SaveData.initialize_bootup_values
    spawn = BlueRegionStart.kanto_spawn
    require!(BlueRegionStart.kanto_compact_maps(spawn)&.size == 182,"published Kanto map registry not ready")
    require!(BlueRegionStart.request_initial("KANTO"),"cannot select published Kanto")
    puts "KANTO_STAGE02_NEW_GAME"
    Game.start_new
    require!(BlueKantoPilot.kanto_current?,"native start did not enter Kanto")
    $game_system.encounter_disabled = true
    $player.party.replace([Pokemon.new(:BULBASAUR,20)])
    Object.send(:define_method,:pbMessage) { |*args| args[1].is_a?(Array) ? 0 : nil }
    Object.send(:define_method,:pbConfirmMessage) { |*args| true }
    pallet, lab, home, rival = [5,6,7,8].map { |source| BlueKantoPilot.kanto_map_id(source) }
    require!([pallet,lab,home,rival].all?,"Pallet map identities absent")
    require!($game_map.map_id==home,"ordinary regional new game did not land in player home")
    start = [$game_player.x,$game_player.y]
    puts "KANTO_STAGE02_CONTROLLED_STEP"
    row = KantoWalkCheck.walk_one([home,*start,2],"Pallet home current build",true)
    require!(row[4]=="native_step_verified","no current physical step")
    puts "KANTO_STAGE02_HOME_EXIT"
    home_out, pallet_entry = leg(home,pallet)
    N.door!(home,pallet,home_out,start,pallet_entry)
    [home,rival,lab].each do |interior|
      puts "KANTO_STAGE02_DOOR_PAIR_#{interior}"
      enter,landing = leg(pallet,interior)
      leave,returning = leg(interior,pallet)
      N.door!(pallet,interior,enter,pallet_entry,landing)
      N.door!(interior,pallet,leave,landing,returning)
      pallet_entry = returning
    end
    puts "KANTO_STAGE02_SAVE_REOPEN"
    slot = "Kanto Stage 02 Current CI"
    path = SaveData.get_full_path(slot)
    require!(!File.exist?(path),"not a fresh isolated slot")
    begin
      require!(Game.save(slot) && File.file?(path),"save failed")
      C.reload_native_slot(path)
      require!($game_map.map_id==pallet && [$game_player.x,$game_player.y]==pallet_entry,"reopen changed location")
    ensure
      File.delete(path) if File.file?(path)
    end
    File.write("Data/blue-kanto-stage02-pallet-proof.txt","KANTO_STAGE02_CURRENT_PALLET_DOORS_SAVE_OK\n")
  end
end
