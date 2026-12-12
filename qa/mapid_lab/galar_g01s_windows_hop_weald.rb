# G01S hosted witness: exact Weald Action pages from the native dry proof;
# use only the loaded production policy, never an override or forged receipt.
module BlueGalarG01LWindows
  def self.make_weald_action(map,side)
    d=BlueGalarWealdDoor::PAIR.fetch(side)
    need(map.events.keys.sort==(side==:postwick ? [1,2,3] : []),"refusing to replace native events")
    e=RPG::Event.new(*d[:cap])
    e.id=BlueGalarWealdDoor::EID
    e.name=d[:name]
    page=e.pages.fetch(0)
    page.through=false
    page.trigger=0
    page.graphic.character_name=""
    page.list=[
      RPG::EventCommand.new(111,0,[12,"BlueGalarWealdDoor.allowed?(self, :#{side})"]),
      RPG::EventCommand.new(201,1,d[:destination].dup),
      RPG::EventCommand.new(0,1,[]),
      RPG::EventCommand.new(412,0,[]),
      RPG::EventCommand.new(0,0,[])
    ]
    map.events[e.id]=e
  end

  def self.weald_action(side,expected)
    d=BlueGalarWealdDoor::PAIR.fetch(side)
    before=pos
    dir=d[:face]
    event=$game_map.events.fetch(BlueGalarWealdDoor::EID)
    need(idle? && before==[d[:map],*d[:stand]] && d[:cap]==[event.x,event.y] &&
      !event.starting && !event.over_trigger? && event.trigger==0 &&
      !$game_player.passable?(before[1],before[2],dir) &&
      event.list.map(&:code)==[111,201,0,412,0] && event.list[1].parameters==d[:destination],
      "unexpected Weald Action page or collision at #{before}")
    $game_player.turn_generic(dir)
    need($game_player.check_event_trigger_there([0]) && event.starting,
      "native Action did not choose the intended event at #{before}")
    i=pbMapInterpreter
    i.setup_starting_event
    need(i.running? && i.get_self.equal?(event) && BlueGalarWealdDoor.contact?(i,side),
      "native interpreter did not bind the exact intended Action event")
    deadline=System.uptime+8
    while i.running? && !$game_temp.player_transferring
      Graphics.update
      Input.update
      i.update
      need(System.uptime<deadline,"native Weald event timed out")
    end
    if expected
      need($game_temp.player_transferring,"native interpreter did not request transfer at #{before}")
      $scene.transfer_player
      while i.running?
        i.update
        need(System.uptime<deadline,"native Weald interpreter did not finish")
      end
      need(idle? && pos==d[:destination].values_at(1,2,3) && $game_player.direction==d[:destination][4],
           "native Action arrived at wrong map, tile or direction: #{pos}")
      @actions << [before[0],*pos]
    else
      need(idle? && pos==before,"closed real story gate unexpectedly moved player: #{pos}")
      @denials << before
    end
  end

  def self.g01s_no_autosave_begin
    need(Dir.empty?(@saves) && pos==[7021,7,7] && $player.party.empty? &&
         SaveData::SAVE_DIR==@saves && !@g01s_saved_auto,"not the isolated pre-walk scope")
    book=EventHandlers.class_variable_get(:@@events).fetch(:on_player_step_taken)
    slots=book.instance_variable_get(:@callbacks)
    proc=slots.fetch(:auto_save)
    need(proc.is_a?(Proc) && proc.source_location==["[Auto Multi Save] Auto Multi Save.rb",37],
         "step autosave slot is not the authenticated Decades handler")
    @g01s_saved_auto=proc
    need(EventHandlers.remove(:on_player_step_taken,:auto_save).equal?(proc) && !slots.key?(:auto_save),
         "failed to detach only the isolated step autosave")
    BlueGalarG01R.checkpoint("detached-stock-step-autosave-in-disposable-process")
  end

  def self.g01s_restore_autosave
    return unless @g01s_saved_auto
    book=EventHandlers.class_variable_get(:@@events).fetch(:on_player_step_taken)
    slots=book.instance_variable_get(:@callbacks)
    need(!slots.key?(:auto_save),"unexpected autosave mutation during this probe")
    EventHandlers.add(:on_player_step_taken,:auto_save,@g01s_saved_auto)
    need(slots[:auto_save].equal?(@g01s_saved_auto) && Dir.empty?(@saves),
         "loss of original native autosave callback or a leaked save")
    @g01s_saved_auto=nil
    BlueGalarG01R.checkpoint("restored-stock-step-autosave-in-disposable-process")
  end

  def self.g01s_before_hop_assertion(label)
    need(!BlueGalarWealdDoor.legitimate_visit?(:postwick) && !BlueGalarWealdDoor.allowed?(Object.new,:postwick),
         "accepting an early or unbound forest entrant")
    step=pos
    need(step==[7000,42,16] && BlueGalarFirstHopBattle.completion_receipt.nil?,
         "early denial is not paired with the actual fresh Hop approach")
    @actions ||= []
    @denials ||= []
    walk(1,30)
    drive(4,nil,true)
    weald_action(:postwick,false)
    walk(*step.values_at(1,2))
    BlueGalarG01R.checkpoint("production-weald-denied-"+label)
  end

  def self.g01s_native_weald_after_hop(receipt)
    need(receipt && BlueGalarFirstHopBattle.completion_receipt==receipt &&
         BlueGalarWealdDoor.legitimate_visit?(:postwick) &&
         pos==[7000,42,16] && @actions.empty? && @denials==[[7000,1,30],[7000,1,30]],
         "forest gate lacks the real bound Hop outcome or early denials")
    party=$player.party
    same=party.first
    mon=same.personalID
    key=receipt[:owner_id]
    walk(1,30)
    weald_action(:postwick,true)
    entered=pos
    native=$game_map
    need(entered==[7022,48,66] && native.width==50 && native.height==72 &&
         native.events.keys==[7022] && verify_visible_and_terrain.empty? &&
         !MapFactoryHelper.mapsConnected?(7000,7022) &&
         !MapFactoryHelper.mapsConnected?(7022,7000),
         "forest renderer, event set or graph alias does not match the approved dry map")
    drive(6,nil,true)
    need(dry_path([24,32]).length==78 && dry_path([33,37]).length==82,
         "native walk to approved forest markers changed")
    trail_start=@moves
    walk(24,32)
    walk(33,37)
    walk(48,66)
    trail_steps=@moves-trail_start
    weald_action(:weald,true)
    need(@actions==[[7000,7022,48,66],[7022,7000,1,30]] && pos==[7000,1,30] &&
         trail_steps>=156 && Dir.empty?(@saves) && $player.party.equal?(party) &&
         $player.party.first.equal?(same) && same.personalID==mon && $player.id==key &&
         BlueGalarFirstHopBattle.completion_receipt==receipt &&
         $PokemonGlobal.instance_variables.none?{|f|f.to_s.match?(/weald/i)},
         "genuine forest return changed the party, used a fake story receipt, or missed its native track")
    BlueGalarG01R.checkpoint("production-weald-native-out-and-back")
    trail_steps
  end
end
