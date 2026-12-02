# Regional candidate doors; original pharmacy must refuse without a validated medicine backend.
load "Data/blue-johto-lighthouse-2f-v57-verified.rb"
module JohtoCianwoodPharmacyCheck
  Q=JohtoOlivineLighthouse2FCleanCheck
  O=Q::O
  LF=Q::LF
  SOURCE="Data/blue-johto-lighthouse-jasmine-source.rb".freeze
  SCRIPT="JohtoCianwoodPharmacyCheck.native_pharmacy".freeze
  SPRITE="NPC_DPP_PokeMart_Man".freeze
  REQ="olivine_medicine_requested".freeze
  GOT="cianwood_medicine_received".freeze
  VISIT="cianwood_visited".freeze
  RESERVED="Farmaceutico: esta medicina foi reservada ao Ampharos do farol.".freeze
  UNREADY="O item de medicina ainda nao foi validado no piloto de Johto.".freeze
  MSG=[RESERVED,UNREADY,UNREADY].freeze
  def self.need(ok,msg); O.require!(ok,"Farmácia Cianwood QA: #{msg}"); end
  def self.messages; @messages; end

  module StoryUI
    def pbMessage(msg,*args)
      q=JohtoCianwoodPharmacyCheck
      q.need(args.empty? && msg==q::MSG[q.messages.size],"Resposta original não é a esperada: #{msg.inspect}")
      q.messages<<msg
      nil
    end
  end

  def self.decode(raw)
    ls=raw.split(LF,-1)
    need(ls.size==4 && ls[0]=="JOHTO_CIANWOOD_PHARMACY_CONFIG_V1" && ls[3]=="" &&
         ls[1].bytesize==24 && ls[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(ls[2],2)
    need(ids.uniq.size==2 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora de QA")
    [ls[1],ids]
  end

  def self.map(id,indoor,factory)
    m=$game_map
    name=indoor ? "Cianwood Pharmacy Clean-Room QA" : "Cianwood Original Dock Regional QA"
    dim=indoor ? [11,11] : [42,66]
    need(m.map_id==id && m.name==name && [m.width,m.height]==dim &&
         m.events.keys.sort==(indoor ? [1,2] : [1]) && m.metadata.outdoor_map==!indoor &&
         (!indoor || m.tileset_id==26) && $map_factory.equal?(factory) &&
         factory.maps.compact.map(&:map_id)==[id] && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?,"Mapa candidato fora de QA")
    O.on_foot!
  end

  def self.not_ready
    j=BlueJohtoOlivineCianwood
    need(j::MEDICINE_ITEM==:SECRETPOTION && !File.exist?(j::MEDICINE_READY) &&
         !File.symlink?(j::MEDICINE_READY) && !GameData::Item.exists?(j::MEDICINE_ITEM) &&
         !@flags.key?(GOT),"Item/marker mudou ou houve concessão")
  end

  def self.native_pharmacy
    interp=pbMapInterpreter
    need(@arming==true && O.position==@stand && $game_player.direction==8 &&
         interp.running? && interp.instance_variable_get(:@event_id)==2,"Atendimento fora da ação física")
    not_ready
    where=@messages.size
    before=@flags.dup
    need(@original.call==false && @flags==before && @messages.size==where+1,
         "Atendimento concedeu medicamento ou alterou história")
    @refusals<<0
  end

  def self.talk(ev)
    need(O.position==@stand && !ev.starting && !pbMapInterpreter.running?,"Interpretador ocupado")
    $game_player.turn_generic(8)
    need($map_factory.getFacingTile(8,$game_player)==[@stand[0],5,5] &&
         $game_player.check_event_trigger_there([0]) && ev.starting,"A não iniciou o atendente de QA")
    interp=pbMapInterpreter; interp.setup_starting_event
    need(interp.running? && interp.instance_variable_get(:@event_id)==2,"A selecionou outro evento")
    @arming=true
    limit=System.uptime+5
    while interp.running?
      interp.update
      need(System.uptime<limit && !$game_temp.player_transferring,"Atendimento não encerrou")
      Graphics.update
    end
    need(O.position==@stand && !ev.starting,"Interação mudou a posição")
  ensure
    @arming=false
  end

  def self.run(cfg,out)
    token,(c,r)=decode(File.binread(cfg,221)); home=[c,38,37]
    Q.phase("CIANWOOD_PHARMACY_CANDIDATE_DRY_DOOR")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
      !defined?(BlueRegions) && !defined?(BlueJohtoOlivineCianwood) && !$DEBUG,"Início fora de QA")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load SOURCE
    j=BlueJohtoOlivineCianwood
    @original=j.method(:pharmacy); @messages=[]; @refusals=[]
    need(@original.owner==j.singleton_class && @original.receiver.equal?(j) &&
         @original.parameters.empty? && File.realpath(@original.source_location.first)==File.realpath(SOURCE),
         "Método da farmácia não veio da fonte fixada")
    j.singleton_class.prepend(StoryUI)
    O.start_new
    factory=$map_factory; map(c,false,factory)
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && $player.party.empty? &&
         ($player.autosave_steps||0)==0 && Dir.empty?(SaveData::SAVE_DIR) &&
         !$game_switches[96] && !$game_switches[97],"Nova partida não é isolada")
    state=BlueRegions.new_state("JOHTO"); $PokemonGlobal.blue_regions=state
    @flags=j.progress
    need(@flags.empty? && BlueRegions.local_achievements(state,"JOHTO").empty?,"Estado frio inválido")
    not_ready
    cold=Marshal.dump(state)
    need(@original.call==false && @messages.empty? && Marshal.dump(state)==cold,
         "Farmácia progrediu antes de chegar a Cianwood")
    @refusals<<0
    @flags[VISIT]=true # Reconstitui apenas a chegada nativa prévia V54.
    expected=Marshal.load(Marshal.dump(state))
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches); badges=$player.badges.dup
    d=$stats.distance_walked; b=$stats.bump_count; surf=$stats.surf_count; wet=$stats.distance_surfed
    scene=Scene_Map.new; $scene=scene; scene.createSpritesets; Graphics.transition(0)
    O.begin_autosave_audit(0)
    enter=Q.cross(scene,c,1,[22,50],r,[5,8],8)
    map(r,true,factory)
    ev=$game_map.events.fetch(2)
    need([ev.x,ev.y]==[5,5] && ev.trigger==0 && !ev.through && ev.character_name==SPRITE &&
         ev.list.map(&:code)==[355,0] && ev.list.first.parameters==[SCRIPT],"Atendente de QA não corresponde")
    art=AnimatedBitmap.new("Graphics/Characters/"+SPRITE)
    need([art.width,art.height]==[256,256],"Arte stock não carregou")
    art.dispose
    @stand=[r,5,6]; legs=[enter["steps"],O.dry_walk(@stand)]
    Q.phase("CIANWOOD_PHARMACY_NO_REQUEST_DENIED")
    need(!@flags.key?(REQ),"Pedido apareceu antes do testemunho")
    talk(ev)
    need(@messages==[RESERVED] && state==expected,"Recusa antes do pedido falhou")
    Q.phase("CIANWOOD_PHARMACY_CERTIFIED_REQUEST_STOCK_ITEM_MISSING")
    @flags[REQ]=true # Reconstitui só o pedido nativo V62, nunca o resultado da farmácia.
    expected["johto_pilot"][REQ]=true
    2.times do
      talk(ev)
      need(state==expected && Marshal.dump($bag)==bag,"Balcão mudou a bolsa ou progressão")
    end
    not_ready
    need(@messages==MSG && @refusals==[0,0,0,0],"Recusas ou diálogos divergiram")
    Q.phase("CIANWOOD_PHARMACY_CANDIDATE_NATIVE_RETURN")
    leave=Q.cross(scene,r,1,[5,9],c,[22,51],2); map(c,false,factory)
    legs<<leave["steps"]<<O.dry_walk(home)
    audit=O.autosave_audit
    stats=[audit[:steps],audit[:walk],audit[:bumps].size,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[31,2,3,30] && stats==[66,66,0,0,0] && O.position==home &&
         $player.autosave_steps==66 && $stats.distance_walked-d==66 && $stats.bump_count==b &&
         $stats.surf_count==surf && $stats.distance_surfed==wet && audit[:landings].empty? &&
         $game_system.save_count==audit[:save_count] && $player.badges==badges && $player.party.empty? &&
         Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
         $PokemonGlobal.blue_regions.equal?(state) && state==expected &&
         BlueRegions.local_achievements(state,"JOHTO").empty? && !defined?(BlueJohtoJasmine),
         "Retorno, contagem, isolamento ou progresso divergiram: #{legs.inspect} #{stats.inspect}")
    not_ready
    markers=[@flags[VISIT]==true,@flags[REQ]==true,@flags.key?(GOT),GameData::Item.exists?(j::MEDICINE_ITEM)]
    data=[home,legs,enter["touched"]+enter["arrived"],[*@stand,8,5,5],@refusals,
          [*markers.map { |v| v ? 1 : 0 },@messages.size],leave["touched"]+leave["arrived"],O.position,stats]
    File.binwrite(out,(["JOHTO_CIANWOOD_PHARMACY_RESULT_V1",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @arming=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
