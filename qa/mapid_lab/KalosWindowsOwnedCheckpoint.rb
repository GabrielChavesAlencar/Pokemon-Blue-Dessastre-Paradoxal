# QA only. Observe the original game's Save UI; never create or rewrite a save here.
module BlueKalosWindowsOwnedCheckpoint
  POINT=[5099,28,17].freeze
  FILE_A="File A".freeze

  def qa_owned_checkpoint_context?
    return false unless @marks["sycamore_real_win"] && @marks["sycamore_new_party_member"]
    f=BlueKalosOpening.flags
    $game_map && $game_player && $player && pos==POINT &&
      f && f["sycamore_won"]==true && f["sycamore_partner"]=="BULBASAUR" &&
      !f.key?("shabboneau_briefed") && BlueKalosCamphrier.r05_open? &&
      !BlueKalosCamphrier.r06_open? && $player.party.map(&:species)==[:FROAKIE,:BULBASAUR]
  end

  def observe(t)
    super
    return unless ENV["BLUE_MAPID_KALOS_CHECKPOINT"]=="save"
    return if @marks["saved"]
    if !@marks["round_trip_field"] && qa_owned_checkpoint_context? &&
       t.event==:return && t.method_id==:update && t.self.equal?($scene) &&
       !$game_player.moving? && !pbMapInterpreterRunning? && !$game_temp.message_window_showing
      need(File.realpath(SaveData::SAVE_DIR).casecmp?(BlueKalosNativeWalk::SAVE) &&
           Dir.empty?(BlueKalosNativeWalk::SAVE) && SaveData.get_newest_save_slot.nil?,
           "QA checkpoint requires an empty isolated profile")
      mark("round_trip_field",POINT.join(","))
    end
    return unless @marks["round_trip_field"]
    r,m,b,call=t.self,t.method_id,t.binding,t.event==:call
    if defined?(VoltseonsPauseMenu) && r.is_a?(VoltseonsPauseMenu) && m==:update && !call
      need(qa_owned_checkpoint_context?,"Save menu outside verified checkpoint")
      entries = r.instance_variable_get(:@entries)
      selected = r.instance_variable_get(:@current_selection)
      unless @checkpoint_save_handler
        MenuHandlers.each(:pause_menu) { |key,entry| @checkpoint_save_handler=entry.fetch("effect") if key==:save }
      end
      ids=entries.each_index.select { |i| entries[i].fetch(:proc).equal?(@checkpoint_save_handler) } if @checkpoint_save_handler
      need(ids && ids.length==1 && selected.is_a?(Integer) && selected.between?(0,entries.length-1),"original Save is not selectable")
      mark("pause_open","native")
      if @checkpoint_save_cursor!=selected
        @checkpoint_save_cursor=selected
        @checkpoint_save_index||=0
        mark("pause_#{@checkpoint_save_index}",[selected,ids.first,entries.length].join(","))
        @checkpoint_save_index+=1
      end
    elsif r.is_a?(PokemonSaveScreen) && m==:slotSelectCommands && call
      label=b.local_variable_get(:choices).fetch(b.local_variable_get(:defaultCmd))
      need(label==FILE_A && qa_owned_checkpoint_context? && Dir.empty?(BlueKalosNativeWalk::SAVE),"not the owned empty File A")
      mark("save_slot",label)
    elsif !call && r.equal?(Game) && m==:save && t.return_value==true &&
          b.local_variable_defined?(:slot) && b.local_variable_get(:slot)==FILE_A
      need(@marks["save_slot"] && qa_owned_checkpoint_context? &&
           SaveData.get_newest_save_slot==FILE_A &&
           Dir.children(BlueKalosNativeWalk::SAVE)==["File A.rxdata"],
           "native save altered progression or used another path")
      mark("saved",FILE_A)
    end
  rescue StandardError => e
    File.binwrite(File.join(BlueKalosNativeWalk::ROOT,"error.txt"),e.full_message)
    exit! 1
  end
end
BlueKalosNativeWalk.singleton_class.prepend(BlueKalosWindowsOwnedCheckpoint)
