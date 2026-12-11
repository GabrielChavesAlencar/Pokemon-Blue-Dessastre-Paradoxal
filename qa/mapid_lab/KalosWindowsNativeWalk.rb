# Windows native R04 trace; never mutates party, achievements, map, or battle verdict.
module BlueKalosNativeWalk
  ROOT = File.realpath(ENV.fetch("BLUE_KALOS_WALK_PROOF"))
  NONCE = ENV.fetch("BLUE_KALOS_WALK_NONCE")
  SAVE = File.realpath(ENV.fetch("BLUE_KALOS_WALK_SAVE"))
  FROAKIE_PROBE = ENV["BLUE_KALOS_AQUACORDE_FROAKIE"] == "1"
  FROAKIE_DUEL = FROAKIE_PROBE && ENV["BLUE_KALOS_FROAKIE_DUEL"] == "1"
  EXPECTED_STARTER_INDEX = FROAKIE_PROBE ? 2 : 1
  EXPECTED_STARTER = FROAKIE_PROBE ? :FROAKIE : :FENNEKIN
  STEPS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  @marks = {}
  @serial = 1

  def self.need(ok, what)
    raise what unless ok
  end
  def self.mark(key, value)
    return if @marks[key]
    @marks[key]=true
    to=File.join(ROOT,key+".txt")
    File.open(to+".tmp","wbx") { |f| f.write(NONCE+","+value.to_s) }
    File.rename(to+".tmp",to)
  end
  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end
  def self.route(target,action)
    from=pos.drop(1)
    events=$game_map.events.values.to_h { |event| [[event.x,event.y],true] }
    seek=[target.x,target.y]
    # Occasionally a timed key lands exactly on this old touch event before
    # its interpreter starts. Never synthesize the event or the destination.
    # Allow one honest step out, so a fresh step back can trigger it normally.
    if action=="touch" && from==seek && $game_map.map_id==5003 && target.id==1
      unless @legacy_r01_retouch
        dir=STEPS.keys.find do |heading|
          dx,dy=STEPS.fetch(heading)
          cell=[from[0]+dx,from[1]+dy]
          $game_map.valid?(*cell) && !events[cell] && $game_player.passable?(*from,heading)
        end
        if dir
          @legacy_r01_retouch=true
          mark("legacy_r01_retouch",[5003,1,*from,dir].join(","))
          return [[dir],dir]
        end
      end
      return nil
    end
    queue,visited=[[from,[]]], {from=>true}
    until queue.empty?
      point,path=queue.shift
      STEPS.each do |dir,(dx,dy)|
        newpoint=[point[0]+dx,point[1]+dy]
        if newpoint==seek
          return [path,dir] if action=="use" || $game_player.passable?(*point,dir)
          next
        end
        next if visited[newpoint] || events[newpoint] || !$game_map.valid?(*newpoint)
        next unless $game_player.passable?(*point,dir)
        visited[newpoint]=true
        queue << [newpoint,path+[dir]]
      end
    end
    nil
  end
  def self.read_owned_request(path)
    data=File.binread(path)
    @request_open_deadline=nil
    data
  rescue Errno::EACCES, Errno::EBUSY
    # The native Windows reader may briefly lose access during the host's
    # atomic request rename. Never advance a request or act on unverified bytes.
    now=Process.clock_gettime(Process::CLOCK_MONOTONIC)
    serial,deadline=@request_open_deadline
    deadline=now+1.0 if serial!=@serial
    @request_open_deadline=[@serial,deadline]
    raise if now>=deadline
    mark("owned_request_sharing_retry",@serial)
    nil
  end

  def self.response
    return if $game_player.moving? || pbMapInterpreterRunning? || $game_temp.message_window_showing
    mark("field_ready",pos.join(","))
    path=File.join(ROOT,"request-#{@serial}.txt")
    return unless File.file?(path)
    raw=read_owned_request(path)
    return unless raw
    nonce,mid,event,action=raw.strip.split("|",4)
    need(nonce==NONCE && %w[touch use].include?(action),"Invalid native route request")
    mid,eid=Integer(mid),Integer(event)
    walk_r06=ENV["BLUE_MAPID_R06_WALK"]=="1"
    legacy=(5000..5010).cover?(mid) || [5022,5071,5099,5109,5110].include?(mid)
    admitted={
      5106=>{0=>"touch",1=>"touch"}, 5111=>{0=>"touch",1=>"touch",2=>"touch"},
      5112=>{0=>"touch",1=>"touch",2=>"touch"}, 5139=>{0=>"touch",1=>"touch",401=>"use"}
    }
    # Add only the central R06 test's actual objects. No R07 bridge, grants or state edits.
    need(legacy || (walk_r06 && admitted.fetch(mid,{}).fetch(eid,nil)==action),
         "Route outside hosted Kalos QA: #{mid}/#{eid}/#{action}")
    target=nil
    steps=face=nil
    if pos.first==mid && eid!=0
      target=$game_map.events.fetch(eid)
      need(target.trigger==(action=="touch" ? 1 : 0),"Native actor or door trigger changed")
      steps,face=route(target,action)
    end
    info=target && [target.id,target.name,target.x,target.y,target.trigger]
    dst=File.join(ROOT,"response-#{@serial}.txt")
    File.open(dst+".tmp","wbx") do |f|
      f.write([NONCE,*pos,$game_player.direction,Array(info).join(","),Array(steps).join(","),face].join("|"))
    end
    File.rename(dst+".tmp",dst)
    @serial+=1
  end

  def self.menu(t,r,m,b,call)
    if !@title && call && m==:pbChoose && r.is_a?(PokemonLoad_Scene)
      need(r.method(:pbChoose).owner==BlueKantoTitle::Scene &&
           r.instance_variable_get(:@blue_kanto_commands).first==_INTL("New Game"),
           "Fresh native title did not offer New Game first")
      @title=true
      @native_load_scene=r
      mark("title","New Game")
    elsif @title && !@in_regions && !@picked && r.equal?(@native_load_scene) && m==:pbUpdate && !call
      mark("title_ready","native_load_scene_updating")
    elsif @title && r.equal?(@native_load_scene) && m==:pbChoose && !call &&
          t.defined_class!=BlueKantoTitle::Scene
      n=t.return_value
      need(n.is_a?(Integer),"Native title did not return a menu index")
      mark("native_title_choice",n)
    elsif r.equal?(BlueKantoTitle) && m==:choose_start_region
      if call
        need(@title,"Kalos region picker did not follow title")
        @in_regions=true
        mark("region_flow_enter","choose_start_region")
      else
        mark("region_flow_return",t.return_value)
        need(t.return_value==:integrated && @picked==:requested,"Kalos chooser didn't accept native request")
        @in_regions=false
        @picked=:accepted
      end
    elsif @in_regions && r.equal?(BlueMapIDLabRegionalStart) && m==:request_initial
      region=b.local_variable_get(:region)
      need(region=="KALOS" && @last_cursor==6,"Refusing a non-Kalos selection in the isolated title")
      if !call
        need(t.return_value==true,"Real Kalos request was not accepted by the authentication gate")
        @picked=:requested
        mark("authenticated_region_request","KALOS,true,index=6")
      end
    elsif @in_regions && r.equal?(BlueKantoTitle) && m==:start_region_names
      if call
        mark("region_titles_enter","building_voice")
      else
        labels=t.return_value
        need(labels.is_a?(Array) && labels.count(_INTL("Kalos"))==1,"Native names did not expose authorized Kalos")
        @regions=labels
        mark("region_titles_complete","#{labels.length},kalos=#{labels.index(_INTL("Kalos"))}")
      end
    elsif @in_regions && r.equal?(BlueMapIDKalosStartSeal) && m==:verified_manifest?
      mark(call ? "region_reseal_enter" : "region_reseal_return",call ? "full_manifest" : t.return_value)
    elsif @in_regions && [:pbMessage,:pbShowCommands].include?(m)
      args=b.local_variables
      labels=args.map { |var| b.local_variable_get(var) }.find { |val| val.equal?(@regions) && @regions }
      if labels
        if call
          mark(m==:pbMessage ? "region_dialog_entry" : "region_menu_controller",
               "#{m},#{labels.length},kalos=#{labels.index(_INTL("Kalos"))}")
          @region_commands_started=true if m==:pbShowCommands
        elsif t.return_value.is_a?(Integer)
          need(labels[t.return_value]==_INTL("Kalos"),"Wrong region in native command list input")
          mark("native_region_choice",t.return_value)
        end
      end
    elsif @in_regions && m==:pbMessageDisplay && call
      args=b.local_variables
      wnd=args.map { |var| b.local_variable_get(var) }.find { |val|
        defined?(Window_AdvancedTextPokemon) && val.is_a?(Window_AdvancedTextPokemon)
      }
      if wnd
        @question_window=wnd
        mark("region_prompt_draw","pbMessageDisplay")
      end
    elsif @in_regions && m==:update && !call
      if r.equal?(@question_window) && !@region_commands_started &&
           r.respond_to?(:pausing?) && r.pausing? && r.visible
        mark("region_prompt_pausing","text_waiting")
      elsif defined?(Window_CommandPokemon) && r.is_a?(Window_CommandPokemon) && r.visible
        # Trace the live widget as well as method calls: parameter names can
        # vary, but no keys go to the chooser until its exact labels are visible.
        labels=r.instance_variable_get(:@commands)
        if @regions && labels.is_a?(Array) && labels==@regions
          @region_commands_started=true
          mark("region_menu",labels.index(_INTL("Kalos")))
          @last_cursor=r.index
          mark("region_menu_cursor_#{r.index}",r.index)
        end
      end
    elsif call && defined?(CharacterSelectionScene) && r.is_a?(CharacterSelectionScene) && m==:pbMidScene
      mark("character","native")
    elsif call && defined?(PokemonEntryScene2) && r.is_a?(PokemonEntryScene2) && m==:pbEntry
      mark("name_cursor",b.local_variable_defined?(:cursorpos) ? b.local_variable_get(:cursorpos) : r.instance_variable_get(:@cursorpos))
    elsif call && defined?(PokemonEntryScene) && r.is_a?(PokemonEntryScene) && m==:pbEntry
      mark("name_keyboard","native")
    elsif !call && m==:pbTrainerName && @marks["character"]
      need($player.name.is_a?(String) && !$player.name.strip.empty?,"No character/name selected")
      mark("identity","native")
    elsif r.equal?(Game) && m==:start_new
      need(@picked==:accepted,"Refusing a real Game.start_new before authenticated Kalos choice")
      @started=true unless call
    end
  end

  def self.trace_team(t,r,m,b,call)
    return unless @in_viola
    value=nil
    case m
    when :to_trainer
      if defined?(GameData::Trainer) && r.is_a?(GameData::Trainer)
        if call
          id=r.id rescue nil
          value=[:source,id]
        else
          trainer=t.return_value
          value=[:materialized,trainer.trainer_type,trainer.name,roster(trainer)] if trainer.is_a?(NPCTrainer)
        end
      end
    when :pbLoadTrainer
      if !call && t.return_value.is_a?(NPCTrainer)
        trainer=t.return_value
        value=[:loaded,trainer.trainer_type,trainer.name,roster(trainer)]
      end
    when :initialize
      if call && r.is_a?(Battle)
        args=b.local_variable_get(:args) if b.local_variable_defined?(:args)
        if args.is_a?(Array) && args[4].is_a?(Array)
          value=[:battle_input,args[4].select { |tr| tr.is_a?(NPCTrainer) }.map { |tr| [tr.trainer_type,tr.name,roster(tr)] }]
        end
      end
    when :boss?
      if r.equal?(BlueCampaign) && b.local_variable_defined?(:trainer)
        trainer=b.local_variable_get(:trainer)
        if trainer.is_a?(NPCTrainer)
          value=[:boss,trainer.trainer_type,trainer.name,roster(trainer),call ? :call : t.return_value]
        end
      end
    when :upgrade_trainer!
      if defined?(BlueEvolutionScaling) && r.equal?(BlueEvolutionScaling)
        mon=b.local_variables.map { |key| b.local_variable_get(key) }.find { |part| part.is_a?(Pokemon) }
        value=[:upgrade,mon.species,mon.level,call ? :call : :return] if mon
      end
    when :species=
      if call && r.is_a?(Pokemon)
        before=r.species rescue nil
        target=b.local_variables.map { |key| b.local_variable_get(key) }.find { |part| [:VIVILLON,:SPEWPA].include?(part) }
        if [:VIVILLON,:SPEWPA].include?(before) || target
          value=[:species_set,before,target]
        end
      end
    end
    return unless value
    @species_trace=(@species_trace||0)+1
    return if @species_trace>35
    frames=caller_locations(2,8).map { |loc| [File.basename(loc.path),loc.lineno,loc.base_label] }
    mark("viola_species_trace_%02d" % @species_trace,
         [m,call ? :call : :return,t.defined_class.to_s,File.basename(t.path),t.lineno,value,frames].inspect)
  rescue StandardError => err
    mark("viola_species_trace_error",err.class)
  end

  def self.roster(trainer)
    Array(trainer.party).first(6).map { |mon| [mon.species,mon.level] }
  end

  def self.observe(t)
    r,m,b,call=t.self,t.method_id,t.binding,t.event==:call
    trace_team(t,r,m,b,call) if @in_viola && [:to_trainer,:pbLoadTrainer,:initialize,:boss?,:upgrade_trainer!,:species=].include?(m)
    unless @field
      if call && m==:main && r.is_a?(Scene_Map)
        need(@picked==:accepted && @started && @marks["identity"] && pos==[5000,2,1] && $game_player.direction==2 &&
             $player.party.empty? && BlueMapIDLabRegionalStart.prologue_pending?("KALOS") &&
             !BlueKalosPostViola.r04_open?, "Invalid actual Kalos New Game spawn/party/badge")
        mark("initial","5000,2,1,2,empty")
        @field=true
      else
        menu(t,r,m,b,call)
      end
      return
    end
    if FROAKIE_PROBE && !FROAKIE_DUEL && call &&
       ((defined?(TrainerBattle) && r.equal?(TrainerBattle) && m==:start) ||
        (defined?(Battle::Scene) && r.is_a?(Battle::Scene) && m==:pbStartBattle) ||
        (r.equal?(BlueKalosOpening) && m==:supply_shop))
      mark("probe_forbidden",m)
      raise "Battle or shop reached during starter-only probe"
    end
    response if !call && m==:update && r.equal?($scene) && r.is_a?(Scene_Map)
    if r.equal?(BlueKalosOpening) && m==:choose_starter && t.defined_class==BlueMapIDKalosStartSeal::PhysicalEvents
      if call
        need(pos.first==5004 && $player.party.empty?,"Starter called outside physical Aquacorde")
        mark("physical_starter_menu","5004")
        @starter_chooser=true
        @starter_choices=BlueKalosOpening::STARTERS.map { |id| GameData::Species.get(id).name } << _INTL("Agora não")
        need(BlueKalosOpening::STARTERS==[:CHESPIN,:FENNEKIN,:FROAKIE], "Original starter options changed")
      elsif t.return_value==true
        @starter_chooser=false
        mon=$player.party.first
        need(@chosen_starter==EXPECTED_STARTER_INDEX && $player.party.size==1 && mon.species==EXPECTED_STARTER && mon.level==5 &&
             !BlueMapIDLabRegionalStart.prologue_pending?("KALOS") && !BlueKalosOpening.route2_open?,
             "Starter receipt differs or skipped mother")
        if FROAKIE_PROBE
          need(!BlueKalosPostViola.r04_open? && !BlueKalosCamphrier.r05_open? &&
               !BlueKalosCamphrier.r06_open? && !@marks["probe_forbidden"],
               "Probe must end before battle or regional progression")
          growth=mon.growth_rate
          stats=[mon.hp,mon.totalhp,mon.attack,mon.defense,mon.spatk,mon.spdef,mon.speed]
          moves=mon.moves.map do |move|
            data=GameData::Move.get(move.id)
            power=data.respond_to?(:power) ? data.power : data.base_damage
            [move.id,move.pp,move.total_pp,data.type,data.category,power,data.accuracy]
          end
          learnset=mon.species_data.moves.select { |level,id| level<=10 }
          exp=mon.exp
          limits=[5,6,7,8].map { |l| growth.minimum_exp_for_level(l) }
          need(stats.all? { |v| v.is_a?(Integer) && v>0 } && stats[0]==stats[1] &&
               exp==limits[0] && limits.each_cons(2).all? { |a,b| a<b } &&
               moves.size.between?(1,4) && moves.all? { |row| row[1].is_a?(Integer) && row[1]>0 && row[1]==row[2] },
               "Froakie must be the untouched live gift")
          metadata=[mon.species,mon.level,pos.first,mon.ability_id,mon.species_data.growth_rate,
                    exp,limits.join(","),stats.join(","),
                    moves.map { |row| row.join(",") }.join(";"),
                    learnset.map { |row| row.join(",") }.join(";")].join("|")
          need(metadata.ascii_only? && metadata.match?(/\A[A-Za-z0-9_,;|]+\z/),
               "Unexpected starter metadata format")
          mark("froakie_metadata",metadata)
        end
        mark("starter",[EXPECTED_STARTER,5,5004].join(","))
      end
    elsif @starter_chooser && [:pbMessage,:pbShowCommands].include?(m)
      labels=b.local_variables.map { |v| b.local_variable_get(v) }.find { |val| val.is_a?(Array) && val==@starter_choices }
      if labels && !call && t.return_value.is_a?(Integer)
        need(t.return_value==EXPECTED_STARTER_INDEX && @last_starter_cursor==EXPECTED_STARTER_INDEX, "Unexpected authentic field choice")
        @chosen_starter=t.return_value
        mark("starter_choice",EXPECTED_STARTER_INDEX)
      end
    elsif @starter_chooser && m==:pbMessageDisplay && call
      wnd=b.local_variables.map { |v| b.local_variable_get(v) }.find { |val|
        defined?(Window_AdvancedTextPokemon) && val.is_a?(Window_AdvancedTextPokemon)
      }
      @starter_prompt=wnd if wnd
    elsif @starter_chooser && m==:update && !call
      if r.equal?(@starter_prompt) && !@marks["starter_choices_visible"] &&
         r.respond_to?(:pausing?) && r.pausing? && r.visible
        mark("starter_prompt_pausing","text_waiting")
      elsif defined?(Window_CommandPokemon) && r.is_a?(Window_CommandPokemon) && r.visible &&
         r.instance_variable_get(:@commands)==@starter_choices
        @last_starter_cursor=r.index
        mark("starter_choices_visible","4")
        mark("starter_cursor_#{r.index}",r.index)
      end
    elsif @starter_chooser && m==:pbConfirmMessage && call && @chosen_starter==EXPECTED_STARTER_INDEX
      mark(FROAKIE_PROBE ? "starter_confirm_froakie" : "starter_confirm_fennekin",EXPECTED_STARTER_INDEX)
    elsif r.equal?(BlueKalosOpening) && m==:aquacorde_plaza && !call && t.return_value==true
      need(pos.first==5004 && BlueKalosOpening.flags["letter_received"]==true &&
           BlueKalosOpening.flags["letter_delivered"]!=true,"Letter not received in Aquacorde")
      mark("letter_received","5004")
    elsif r.equal?(BlueKalosOpening) && m==:mother && t.defined_class==BlueMapIDKalosStartSeal::PhysicalEvents && !call && t.return_value==true
      need(pos.first==5001 && BlueKalosOpening.flags["letter_delivered"]==true &&
           BlueKalosOpening.route2_open? && !BlueMapIDLabRegionalStart.prologue_in_progress?("KALOS"),
           "Mother did not receive the original letter or complete the local prologue")
      mark("mother_letter","5001")
    elsif r.equal?(BlueKalosOpeningBattle) && m==:viola
      if call
        need(pos.first==5010 && !BlueKalosPostViola.r04_open? &&
             BlueKalosOpening.flags["letter_delivered"]==true,
             "Viola attempt did not start from an authentic pre-badge save")
        if FROAKIE_DUEL
          mon=$player.party.first
          need($bag.quantity(:POTION)==0 && mon.species==:FROAKIE && mon.level==5 &&
               mon.moves.map { |v| [v.id,v.pp] }==[[:GROWL,40],[:POUND,35],[:WATERGUN,25]],
               "Duel requires the native exact fresh Froakie and zero pre-Viola Potions")
          mark("froakie_viola_zero",0)
        end
        @in_viola=true
        # Native campaign binds trainer levels when the battle is built.
        # Level-ups earned by the player's party during battle don't rebuild opponents.
        authored=[[:SURSKIT,10],[:VIVILLON,12]]
        @viola_scaling=BlueCampaign.active?
        @viola_player_begin=$player.party.reject(&:egg?).map(&:level).max || 1
        if @viola_scaling
          percent=BlueCampaign.master? ? 90 : 70
          effective=[[@viola_player_begin*percent/100,1].max,GameData::GrowthRate.max_level].min
          @viola_expected=authored.map { |mon| [mon.first,effective] }
        else
          @viola_expected=authored
        end
        mark("viola_expected_at_start",@viola_expected.inspect)
        mark("viola_npc","5010,211")
      else
        if t.return_value==true
          need(BlueKalosPostViola.r04_open? && @marks["viola_win"],"R04 was not earned by a native battle")
          mark("viola_receipt","BUG")
        elsif @marks["viola_loss"]
          need(!BlueKalosPostViola.r04_open?,"Viola loss granted BUG")
          mark("viola_rejected","closed")
        end
        @in_viola=false
      end
    elsif @in_viola && r.is_a?(Battle::Scene) && m==:pbCommandMenuEx
      @command=call
      if call
        actor=$player.party.first
        battle=r.instance_variable_get(:@battle)
        foe=battle.battlers[1]
        side=Array(battle.instance_variable_get(:@opponent))
        trainer=side.first
        party=trainer && trainer.party.map { |mon| [mon.species,mon.level] }
        mark("viola_observed", [trainer ? trainer.trainer_type : "missing",
             trainer ? trainer.name : "missing",party.inspect,foe.species,foe.level].join("|"))
        need(side.size==1 && trainer && trainer.trainer_type==:BLUE_KALOS_VIOLA && trainer.name=="Viola" &&
             BlueCampaign.boss?(trainer),
             "Wrong live Viola trainer identity")
        # Compare exact species and fixed levels against the native entry roster.
        need(@viola_expected && party==@viola_expected && @viola_expected.include?([foe.species,foe.level]),
             "Wrong live Viola roster. Battle start expected #{@viola_expected.inspect}; got #{party.inspect}; active=#{@viola_scaling}")
        if actor.level>@viola_player_begin
          mark("viola_native_level_up",[ @viola_player_begin,actor.level,foe.level ].join(","))
        end
        @turn=(@turn||0)+1
        mark("viola_opponent", "#{foe.species},#{foe.level}")
        mark("battle_turn_#{@turn}",[actor.hp,actor.totalhp,0,r.instance_variable_get(:@lastCmd).first].join(","))
      else
        mark("battle_selected_#{@turn}",t.return_value)
      end
    elsif @in_viola && r.is_a?(Battle::Scene) && m==:pbFightMenu
      @fight=call
      if call

        battle=r.instance_variable_get(:@battle)
        moves=battle.battlers.first.moves
        if FROAKIE_DUEL
          foe=battle.battlers[1]
          desired={SURSKIT: :POUND, VIVILLON: :WATERGUN}.fetch(foe.species)
          index=moves.index { |move| move.id==desired && move.pp>0 }
          slots=moves.each_index.select { |i| moves[i] && moves[i].id }
          need(index && slots.include?(index),"No observed Froakie move against Viola")
          mark("viola_fight_occupied_#{@turn}",slots.join("|"))
          @viola_fight_cursor_last=nil
        else
          index=moves.index { |move| move.id==:EMBER && move.pp>0 } ||
                moves.index { |move| [:SCRATCH,:TACKLE].include?(move.id) && move.pp>0 }
        end
        need(index,"No real usable move")
        mark("battle_attack_#{@turn}",index)
        mark("viola_selected_move_#{@turn}",moves[index].id)
      end
    elsif @in_viola && r.is_a?(Battle::Scene) && m==:pbUpdate && !call
      sprites=r.instance_variable_get(:@sprites)
      if @command && (w=sprites["commandWindow"]) && w.visible
        mark("battle_cursor_#{@turn}_#{w.index}","visible")
      elsif @fight && (w=sprites["fightWindow"]) && w.visible
        mark("battle_move_#{@turn}_#{w.index}","visible")
        if FROAKIE_DUEL
          now=Process.clock_gettime(Process::CLOCK_MONOTONIC)
          old=@viola_fight_cursor_last
          if !old || old[0]!=w.index || now-old[1]>=0.36
            @viola_fight_cursor_seq=(@viola_fight_cursor_seq||0)+1
            mark("viola_fight_cursor_%02d_%04d" % [@turn,@viola_fight_cursor_seq],w.index)
            @viola_fight_cursor_last=[w.index,now]
          end
        end
      end
    elsif @in_viola && r.is_a?(Battle) && m==:pbEndOfBattle && !call
      need(@marks["viola_opponent"] && [1,2].include?(r.decision),"Viola battle did not resolve ordinarily")
      mark(r.decision==1 ? "viola_win" : "viola_loss","native")
      need(!BlueKalosPostViola.r04_open?,"Battle grant happened before the exact callback returned") if r.decision==2
      mark("rival_return",r.decision==1 ? "victory" : "defeat")
    end
  rescue StandardError => e
    File.binwrite(File.join(ROOT,"error.txt"),e.full_message)
    exit! 1
  end

  def self.install
    need($DEBUG==false && Dir.empty?(SAVE) && NONCE.match?(/\A[0-9a-f]{32}\z/) &&
         ENV.fetch("RUNNER_ENVIRONMENT")=="github-hosted","Invalid native walk harness scope")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,SAVE.freeze)
    need(BlueMapIDKalosStartSeal.bind!(ENV.fetch("BLUE_KALOS_BOOT_SHA256")) &&
         BlueMapIDLabRegionalStart.available?("KALOS"),"Actual compiler receipt or authentic Kalos start refused")
    mark("bootstrap","native_seal:5000,2,1,2")
    need(BlueKalosViolaAuthoredTeam.install!,"Scoped authentic Viola team bridge refused")
    @trace = TracePoint.new(:call,:return) { |t| observe(t) }
    @trace.enable
  end
end
