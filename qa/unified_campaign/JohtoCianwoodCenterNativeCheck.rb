# Cianwood Center door and the Essentials recovery effects, on a synthetic party.
module JohtoCianwoodCenterNativeCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze
  SCRIPT="pbSetPokemonCenter; $player.heal_party".freeze

  def self.need(ok,msg); O.require!(ok,"Cianwood Center QA: #{msg}"); end

  def self.stock_world?
    !defined?(BlueRegions) && !defined?(BlueJohtoCianwoodCianwood) && $PokemonGlobal &&
      !$PokemonGlobal.respond_to?(:blue_regions,true) && !$PokemonGlobal.respond_to?(:blue_regions=,true) &&
      !$PokemonGlobal.instance_variable_defined?(:@blue_regions)
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_CIANWOOD_CENTER_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire regional inválido")
    ids=O.integers(lines[2],2)
    need(ids.uniq.length==2 && ids.all? { |id| (800...1000).cover?(id) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.cross(scene,src,threshold,dst,arrival,dir)
    ev=$game_map.events.fetch(1)
    need(ev.list.map(&:code)==[201,0] && ev.list.first.parameters==[0,dst,*arrival,dir,0],
         "Soleira não tem a transferência revisada")
    row=O.cross(scene,{"source"=>src,"event"=>1,"threshold"=>threshold,
                      "destination"=>dst,"arrival"=>arrival},dry:true)
    need($game_player.direction==dir,"Direção de chegada divergiu")
    row
  end

  def self.checkpoint
    [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,
     $PokemonGlobal.pokecenterY,$PokemonGlobal.pokecenterDirection]
  end

  def self.recovery_counts(party)
    [party.length,party.count(&:fainted?),party.count { |p| p.status!=:NONE },
     party.count { |p| p.moves.any? { |m| m.pp<m.total_pp } }]
  end

  def self.talk(room)
    ev=$game_map.events.fetch(2)
    at=[room,8,12]
    need(O.position==at && [ev.x,ev.y]==[8,11] && ev.trigger==0 && !ev.through &&
         ev.character_name=="NPC_DPP_PokeCenter_Nurse" && ev.list.map(&:code)==[355,0] &&
         ev.list.first.parameters==[SCRIPT] && !ev.starting && !pbMapInterpreter.running?,
         "Enfermeira não é o evento físico com cura stock")
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,"Botão de ação não selecionou a enfermeira")
    interpreter=pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==ev.id,
         "Interpretador não iniciou a enfermeira")
    deadline=System.uptime+5
    while interpreter.running?
      interpreter.update
      need(!$game_temp.player_transferring && System.uptime<deadline,"Cura pediu transferência ou ficou pendente")
      Graphics.update
    end
    need(O.position==at && !ev.starting,"Interação mudou a posição ou ficou pendente")
    O.position
  end

  def self.run(cfg,result)
    token,(city,room)=decode_config(File.binread(cfg,241))
    home=[city,33,37]
    File.binwrite(PHASE,"CIANWOOD_CENTER_NATIVE_FACADE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoCianwoodCianwood) && !$DEBUG,
         "Ensaio não começa no cais seco já comprovado")
    O.start_new
    need(O.position==home && $game_map.name=="Cianwood Original Dock Regional QA" &&
         ($player.autosave_steps||0)==0 && $player.party.empty? && Dir.empty?(SaveData::SAVE_DIR) &&
         stock_world? && $game_map.events.keys==[1],
         "Novo jogo não é isolamento regional")
    before_checkpoint=checkpoint
    badge_array=$player.badges.dup
    money=$player.money
    distance=$stats.distance_walked
    stock=[$player.method(:heal_party),Object.instance_method(:pbSetPokemonCenter),Pokemon.instance_method(:heal)]
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    initial=O.position
    into=cross(scene,city,[31,46],room,[8,18],8)
    legs=[into["steps"]]
    need($game_map.name=="Cianwood Pokemon Center Clean-Room QA" && [$game_map.width,$game_map.height]==[17,21] &&
         $game_map.events.keys.sort==[1,2],"Fachada não abre para a sala de recuperação esperada")
    legs << O.dry_walk([room,8,12])

    File.binwrite(PHASE,"CIANWOOD_CENTER_NATIVE_DAMAGED_PARTY")
    # Set up the disposable party only after all outbound walking: native
    # travel cannot heal or hurt it before the physical nurse interaction.
    a=Pokemon.new(:BULBASAUR,10)
    b=Pokemon.new(:PIKACHU,10)
    need([a,b].all? { |p| p.totalhp>2 && p.moves.first && p.moves.first.total_pp>0 },
         "Espécies da amostra não têm HP e PP suficientes")
    a.hp=0
    b.hp=1
    b.status=:PARALYSIS
    [a,b].each { |p| p.moves.first.pp=0 }
    $player.party.replace([a,b])
    party_ids=$player.party.map(&:personalID)
    before=recovery_counts($player.party)
    need(before==[2,1,1,2] && b.status==:PARALYSIS && checkpoint==before_checkpoint &&
         before_checkpoint[0]!=room && $player.party.all? { |p| p.hp<p.totalhp },
         "A amostra não começa ferida/com PP faltando ou já tem o checkpoint")

    File.binwrite(PHASE,"CIANWOOD_CENTER_NATIVE_NURSE_HEAL_AND_CHECKPOINT")
    act=talk(room)
    healed_checkpoint=checkpoint
    healed=recovery_counts($player.party)
    need($player.party==[a,b] && $player.party.map(&:personalID)==party_ids && healed==[2,0,0,0] &&
         $player.party.all? { |p| p.hp==p.totalhp && p.moves.all? { |m| m.pp==m.total_pp } } &&
         healed_checkpoint==[room,8,12,8] && healed_checkpoint!=before_checkpoint &&
         [$player.method(:heal_party),Object.instance_method(:pbSetPokemonCenter),Pokemon.instance_method(:heal)]==stock,
         "O botão não recuperou mesmo grupo (HP, status, PP) ou não registrou o checkpoint stock")

    File.binwrite(PHASE,"CIANWOOD_CENTER_NATIVE_OUTDOOR_RETURN")
    out=cross(scene,room,[8,19],city,[31,47],2)
    legs << out["steps"]
    legs << O.dry_walk(home)
    audit=O.autosave_audit
    movement=[audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]
    need(legs==[17,6,7,16] && O.position==home && movement==[46,46,46,46] &&
         [audit[:thresholds],audit[:bumps],audit[:landings]]==[[],[],[]],
         "Trajeto nativo divergiu: trechos=#{legs.inspect} passos=#{movement.inspect}")
    need(checkpoint==healed_checkpoint && recovery_counts($player.party)==healed &&
         $player.party.map(&:personalID)==party_ids && $player.badges==badge_array && $player.money==money &&
         $game_system.save_count==audit[:save_count] && Dir.empty?(SaveData::SAVE_DIR) && stock_world? &&
         $game_map.events.keys==[1] && !pbMapInterpreter.running?,
         "Saída do Centro não conservou checkpoint, cura, dinheiro, insígnias ou saves")
    heal_proof=[*before,*healed]
    data=[initial,legs,[*into["touched"],*into["arrived"]],act,heal_proof,healed_checkpoint,
          [*out["touched"],*out["arrived"]],O.position,
          [audit[:steps],$stats.distance_walked-distance,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_CIANWOOD_CENTER_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
