# Cianwood clean-room controls. Chuck is real art and logic, but no battle is staged.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoCianwoodWaterfallCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  SOURCE="Data/blue-johto-cianwood-chuck-qa.rb".freeze
  CHUCK="JohtoCianwoodWaterfallCheck.native_chuck".freeze
  WINCH="JohtoCianwoodWaterfallCheck.native_winch".freeze
  WATER=[[13,8],[13,9]].freeze
  WFLAG="cianwood_chuck_waterfall_off".freeze
  PROMPT="Girar o guincho?".freeze
  MSG=["Chuck: encontre o Ginasio de Cianwood e interrompa a queda d'agua.",
       "A agua do Ginasio de Cianwood parou de cair.",
       "A equipe de Chuck ainda nao esta compilada no piloto de Johto."].freeze
  def self.need(ok,msg); O.require!(ok,"Guincho Cianwood QA: #{msg}"); end
  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoCianwoodWaterfallCheck
      q.need(args.empty? && msg==q::MSG[q.messages.size],"Resposta original divergente")
      q.messages<<msg
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_CIANWOOD_WATERFALL_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |n| (800...1000).cover?(n) },"Mapas fora de QA")
    [ls[1],ids]
  end

  def self.map(id,inside,factory)
    m=$game_map
    name=inside ? "Cianwood Gym Waterfall Clean-Room QA" : "Cianwood Original Dock Regional QA"
    need([m.map_id,m.name,[m.width,m.height],m.events.keys.sort,m.metadata.outdoor_map]==
         [id,name,inside ? [25,21] : [42,66],inside ? [1,2,3] : [1],!inside] &&
         (!inside || m.tileset_id==26) && $map_factory.equal?(factory) &&
         factory.maps.compact.map(&:map_id)==[id] && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?,"Mapa fora de QA")
    O.on_foot!
  end

  def self.action?(id,the_pos)
    interp=pbMapInterpreter
    @armed==id && O.position==the_pos && $game_player.direction==8 &&
      interp.running? && interp.instance_variable_get(:@event_id)==id
  end

  def self.water_tiles
    WATER.map { |point| $game_map.data[*point,2] }
  end

  def self.native_chuck
    need(action?(2,[@room,13,11]) && !@story.trainers_ready? && !@story.storm_earned? &&
      @flags["cianwood_visited"]==true && @story.earned?("FOG"),"Chuck fora do estado fixado")
    old=@flags.dup
    active=@flags[WFLAG]!=true
    need(water_tiles==(active ? [96,96] : [0,0]),"Imagem candidata não acompanha guincho")
    trace=TracePoint.new(:call) do |point|
      if defined?(TrainerBattle) && point.self.equal?(TrainerBattle) && point.method_id==:start
        @battles+=1
        need(false,"Não era permitido começar combate")
      end
    end
    outcome=nil
    trace.enable { outcome=@chuck.call }
    need(outcome==false && @flags==old && !@story.storm_earned? &&
         @messages.last==MSG[active ? 0 : 2],"Chuck não recusou pelo motivo exato")
    @decisions<<0
  end

  # Fixture response only; the original project callback handles story state.
  def self.pbConfirmMessage(prompt)
    need(@armed==3 && prompt==PROMPT && [false,true].include?(@planned),"Prompt fora do guincho")
    value=@planned
    @prompts<<(value ? 1 : 0)
    @planned=nil
    value
  end

  def self.native_winch
    need(action?(3,[@room,10,3]),"Guincho fora da posição exata")
    old=@flags.dup
    if @flags[WFLAG]==true
      need(water_tiles==[0,0] && @winch.call==false && @flags==old,
           "Guincho repetido alterou estado")
      @decisions<<0
      return
    end
    need(water_tiles==[96,96],"Cascata candidata sumiu antes de A")
    unless pbConfirmMessage(PROMPT)
      need(@flags==old && water_tiles==[96,96],"Cancelar alterou guincho")
      @decisions<<0
      return
    end
    need(@winch.call==true && @flags==old.merge({WFLAG=>true}) && @messages.last==MSG[1],
         "Só a fonte original pode desligar")
    WATER.each { |x,y| $game_map.data[x,y,2]=0 }
    need(water_tiles==[0,0],"Decoração stock não foi removida")
    @decisions<<1
  end

  def self.talk(scene,id,where,actor)
    ev=$game_map.events.fetch(id)
    need(O.position==where && [ev.x,ev.y]==actor && !ev.starting && !pbMapInterpreter.running?,
         "Ação sem aproximação física")
    $game_player.turn_generic(8)
    need($map_factory.getFacingTile(8,$game_player)==[where[0],*actor] &&
         $game_player.check_event_trigger_there([0]) && ev.starting,"A não iniciou evento")
    interp=pbMapInterpreter; interp.setup_starting_event
    need(interp.running? && interp.instance_variable_get(:@event_id)==id,"A selecionou outro evento")
    @armed=id
    deadline=System.uptime+5
    while interp.running?
      interp.update
      need(System.uptime<deadline && !$game_temp.player_transferring,"Ação não encerrou")
      Graphics.update
    end
    scene.updateMaps; scene.updateSpritesets; Graphics.update
    need(O.position==where && !ev.starting,"Ação moveu jogador")
  ensure
    @armed=nil
  end

  def self.run(cfg,out)
    token,(c,r)=decode(File.binread(cfg,221))
    home=[c,38,37]; @room=r; chuck_stand=[r,13,11]; winch_stand=[r,10,3]
    Q.phase("CIANWOOD_WINCH_ORIGINAL_FACADE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SOURCE
    @story=BlueJohtoOlivineCianwood
    @chuck=@story.method(:chuck); @winch=@story.method(:chuck_waterfall)
    ready=@story.const_get(:TRAINERS_READY,false)
    need([@chuck,@winch].all? { |m| m.owner==@story.singleton_class && m.receiver.equal?(@story) &&
      m.parameters.empty? && File.realpath(m.source_location.first)==File.realpath(SOURCE) } &&
      ready=="Data/blue-johto-cianwood-ready.txt" && !File.exist?(ready) && !File.symlink?(ready),
      "Fonte ou backend fora do piloto")
    @story.singleton_class.prepend(StoryUI)
    @messages=[]; @decisions=[]; @prompts=[]; @battles=0
    O.start_new
    factory=$map_factory; map(c,false,factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
       ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
       !$game_switches[96] && !$game_switches[97],"Perfil descartável inválido")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    @flags=@story.progress
    need(@flags.empty? && @winch.call==false && @flags.empty? && @messages.empty? &&
         BlueRegions.local_achievements(state,"JOHTO").empty?,"Guincho aceitou sem chegada")
    @decisions<<0
    @flags["cianwood_visited"]=true
    need(BlueRegions.award(state,"JOHTO","FOG") && @story.earned?("FOG"),"Fog V36 não foi reconstituída")
    expected=Marshal.load(Marshal.dump(state)); expected["johto_pilot"][WFLAG]=true
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    dist=$stats.distance_walked; bumps=$stats.bump_count; surf=$stats.surf_count; wet=$stats.distance_surfed
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    enter=Q.cross(scene,c,1,[15,35],r,[13,18],8); map(r,true,factory)
    actor=$game_map.events.fetch(2); control=$game_map.events.fetch(3)
    need([actor.x,actor.y,actor.character_name]==[13,10,"NPC_HGSS_Chuck"] &&
        [control.x,control.y,control.tile_id]==[10,2,1993] &&
        [actor,control].zip([CHUCK,WINCH]).all? { |ev,call|
          ev.trigger==0 && !ev.through && ev.list.map(&:code)==[355,0] && ev.list.first.parameters==[call]
        },"Atores e ações fora do contrato")
    art=AnimatedBitmap.new("Graphics/Characters/NPC_HGSS_Chuck")
    need([art.width,art.height]==[256,256],"Sprite stock não carregou")
    art.dispose
    Q.phase("CIANWOOD_CHUCK_NATIVE_WATERFALL_STILL_ON")
    legs=[enter["steps"],O.dry_walk(chuck_stand)]
    initial=water_tiles
    talk(scene,2,chuck_stand,[13,10])
    need(@decisions==[0,0] && initial==[96,96] && !@flags.key?(WFLAG),"Água não bloqueou o desafio")
    Q.phase("CIANWOOD_WINCH_DECLINE_CONFIRM_REPEAT")
    legs<<O.dry_walk(winch_stand)
    # Compare all local table cells (no edits to any non-decoration tile).
    before=Array.new(3) { |z| (0...21).flat_map { |y| (0...25).map { |x| $game_map.data[x,y,z] } } }.flatten
    @planned=false
    talk(scene,3,winch_stand,[10,2])
    need(@decisions==[0,0,0] && !@flags.key?(WFLAG),"Negar não preservou a cascata")
    @planned=true
    talk(scene,3,winch_stand,[10,2])
    need(@decisions==[0,0,0,1] && state==expected && @prompts==[0,1],"Aceitar não desligou uma vez")
    talk(scene,3,winch_stand,[10,2])
    after=Array.new(3) { |z| (0...21).flat_map { |y| (0...25).map { |x| $game_map.data[x,y,z] } } }.flatten
    need(before.each_index.select { |i| before[i]!=after[i] } == WATER.map { |x,y| x+25*(y+42) } &&
        state==expected && @prompts==[0,1],"Alteração visual passou de dois tiles")
    final=water_tiles
    Q.phase("CIANWOOD_CHUCK_NATIVE_NO_TRAINER_BACKEND_RETURN")
    legs<<O.dry_walk(chuck_stand)
    talk(scene,2,chuck_stand,[13,10])
    need(@decisions==[0,0,0,1,0,0] && @messages==MSG && state==expected,"Chuck progrediu indevidamente")
    leave=Q.cross(scene,r,1,[13,19],c,[15,36],2); map(c,false,factory)
    legs<<leave["steps"]<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[25,7,11,11,8,24] && stats==[86,86,0,0,0] && O.position==home &&
         $player.autosave_steps==86 && $stats.distance_walked-dist==86 && $stats.bump_count==bumps &&
         $stats.surf_count==surf && $stats.distance_surfed==wet && audit[:landings].empty? &&
         $game_system.save_count==audit[:save_count] && $player.badges==badges &&
         $player.party.empty? && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
         $PokemonGlobal.blue_regions.equal?(state) && state==expected &&
         BlueRegions.local_achievements(state,"JOHTO")==["FOG"] && !@story.storm_earned? &&
         @battles==0,"Retorno ou estado divergiu")
    flags=[@flags["cianwood_visited"] ? 1 : 0,@flags[WFLAG] ? 1 : 0,
           @flags["cianwood_chuck_defeated"] ? 1 : 0,@battles,@messages.size]
    data=[home,legs,enter["touched"]+enter["arrived"],[*chuck_stand,8,13,10],
          [*winch_stand,8,10,2],@decisions,@prompts,initial+final,flags,
          leave["touched"]+leave["arrived"],stats]
    File.binwrite(out,(["JOHTO_CIANWOOD_WATERFALL_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @armed=nil
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
