# Real native doors and Action Button, untouched regional intro; no breeding.
module JohtoR34DayCareCheck
  O=JohtoOpeningNativeCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  LF=10.chr.freeze

  def self.need(ok,msg); O.require!(ok,"R34 Creche QA: #{msg}"); end
  def self.active?; @active == true; end
  def self.messages; @messages; end
  def self.intros; @intros; end

  module StoryWitness
    def day_care
      return super unless JohtoR34DayCareCheck.active?
      before=progress["ilex_passed"]==true
      answer=super
      JohtoR34DayCareCheck.intros << [before,answer,progress["route34_daycare_met"]==true]
      answer
    end

    def pbMessage(text,*args)
      return super unless JohtoR34DayCareCheck.active?
      JohtoR34DayCareCheck.messages << text.to_s
      nil
    end
  end

  def self.decode_config(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.length==4 && lines[0]=="JOHTO_R34_DAYCARE_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,
         "Wire regional inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.length==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora do fixture regional")
    [lines[1],ids]
  end

  def self.cross(scene,src,threshold,dst,arrival,dir)
    ev=$game_map.events.fetch(1)
    need(ev.list.map(&:code)==[201,0] && ev.list.first.parameters==[0,dst,*arrival,dir,0],
         "A soleira não contém exatamente a transferência física revisada")
    data={"source"=>src,"event"=>1,"threshold"=>threshold,"destination"=>dst,"arrival"=>arrival}
    row=O.cross(scene,data,dry:true)
    need(row["arrived"]==[dst,*arrival] && $game_player.direction==dir,"Chegada fora da face/posição esperadas")
    row
  end

  def self.native_daycare
    care=$PokemonGlobal.day_care
    need(care.is_a?(DayCare) && care.equal?($PokemonGlobal.instance_variable_get(:@day_care)),
         "Day Care global não é o serviço nativo")
    care
  end

  def self.daycare_service_snapshot(care)
    # The native walking callback mutates exactly @step_counter even while
    # empty. Compare all other state together (including empty slot contents).
    fields=care.instance_variables.sort.reject { |key| key==:@step_counter }
    Marshal.dump(fields.map { |key| [key,care.instance_variable_get(key)] })
  end

  def self.unchanged_dialogue_state(care)
    [Marshal.dump(care),$stats.day_care_deposits,$stats.day_care_levels_gained,
     $player.money,$player.badges.dup,$player.party.map(&:personalID),$bag.quantity(:HM01)]
  end

  def self.talk(scene,room)
    at=[room,3,6]
    ev=$game_map.events.fetch(2)
    need(O.position==at && [ev.x,ev.y]==[3,5] && ev.trigger==0 &&
         ev.character_name=="NPC_COLO_Fun_Old_Lady" && !ev.through &&
         ev.list.map(&:code)==[355,0] && ev.list.first.parameters==["BlueJohtoGoldenrod.day_care"] &&
         !ev.starting && !pbMapInterpreter.running?,"A senhora não é o evento físico revisado")
    old=@intros.size
    care=native_daycare
    native_before=unchanged_dialogue_state(care)
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && ev.starting,
         "Botão de ação não selecionou a senhora")
    interpreter=pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==ev.id,
         "Interpretador não executou o evento original da Creche")
    frame=System.uptime+5
    while interpreter.running?
      interpreter.update
      need(!$game_temp.player_transferring && System.uptime<frame,"Evento ficou pendente ou transferiu jogador")
      Graphics.update
    end
    need(O.position==at && @intros.size==old+1 && !ev.starting,
         "A ação física não disparou exatamente um diálogo")
    need(native_daycare.equal?(care) && unchanged_dialogue_state(care)==native_before,
         "A conversa alterou serviço da Creche, bolsa, grupo ou insígnias (tentativa #{old+1})")
    O.position
  end

  def self.run(config,result)
    token,(route,city,room)=decode_config(File.binread(config,241))
    home=[route,34,28]
    File.binwrite(PHASE,"DAYCARE_ROUTE_FACADE")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoGoldenrod) && !defined?(BlueMusic) &&
         !$DEBUG,"Ensaio não é base regional limpa")
    %w[registry regions pilot].each { |name| load "Data/blue-johto-well-#{name}.rb" }
    load "Data/blue-johto-ilex-goldenrod.rb"
    # That optional pilot presentation requires BlueMusic from a separate
    # installer, which is not part of this isolated room fixture.
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Callback audiovisual fora da revisão")
    original=BlueJohtoGoldenrod.method(:day_care)
    BlueJohtoGoldenrod.singleton_class.prepend(StoryWitness)
    need(BlueJohtoGoldenrod.method(:day_care).super_method==original,"Witness não chama a função real")
    @active=true; @messages=[]; @intros=[]
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         ($player.autosave_steps||0)==0 && $player.party.empty? && $bag.quantity(:HM01)==0,
         "Novo jogo não começou no pátio original em isolamento")
    region=BlueRegions.new_state("JOHTO")
    $PokemonGlobal.blue_regions=region
    flags=BlueJohtoGoldenrod.progress
    need(flags.empty?,"Ensaio não começa com progresso vazio")
    care=native_daycare
    first_daycare_step=care.step_counter
    frozen_services=daycare_service_snapshot(care)
    first_service_stats=[$stats.day_care_deposits,$stats.day_care_levels_gained]
    need(first_daycare_step==0 && care.slots.size==DayCare::MAX_SLOTS && care.count==0 &&
         care.slots.none?(&:filled?) && care.egg_generated==false && first_service_stats==[0,0],
         "Serviço Day Care não inicia zerado e vazio")
    native_step=DayCare.instance_method(:update_on_step_taken)
    native_step_source=native_step.source_location
    need(native_step_source==["[[MUI] Enhanced Pokemon UI] [002] Legacy Data.rb",84],
         "Callback de passos da Creche não é o plugin Decades MUI pinado")
    badges=$player.badges.dup
    money=$player.money
    distance=$stats.distance_walked
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    legs=[]
    initial=O.position
    into=cross(scene,route,[35,9],room,[3,11],8)
    need($game_map.name=="Route 34 Day Care Regional QA" && [$game_map.width,$game_map.height]==[9,14],
         "Chegada não usou a sala limpa proposta")
    legs << into["steps"]
    legs << O.dry_walk([room,3,6])
    File.binwrite(PHASE,"DAYCARE_DENIED_WITHOUT_ILEX")
    first_stance=talk(scene,room)
    need(@intros==[[false,false,false]] && @messages.empty? && flags.empty?,
         "A introdução aconteceu antes da saída de Ilex")

    # Only now seed the one exact precondition previously observed by the
    # green Ilex Route34 native receipt, without replaying that story.
    flags["ilex_passed"]=true
    File.binwrite(PHASE,"DAYCARE_FIRST_INTRO")
    talk(scene,room)
    need(@intros==[[false,false,false],[true,true,true]] &&
         @messages==["Day Care: cuidamos de Pokemon aqui na Rota 34."] &&
         flags=={"ilex_passed"=>true,"route34_daycare_met"=>true},
         "Primeiro diálogo não executou a introdução legítima uma vez")

    File.binwrite(PHASE,"DAYCARE_EXIT_AND_REENTER")
    out=cross(scene,room,[3,12],route,[35,10],2)
    legs << out["steps"]
    into_again=cross(scene,route,[35,9],room,[3,11],8)
    legs << into_again["steps"]
    legs << O.dry_walk([room,3,6])
    File.binwrite(PHASE,"DAYCARE_REPEAT_INTRO")
    repeat_stance=talk(scene,room)
    need(@intros==[[false,false,false],[true,true,true],[true,false,true]] &&
         @messages==["Day Care: cuidamos de Pokemon aqui na Rota 34.",
                     "Day Care: volte para conhecer nossos servicos quando estiverem prontos."],
         "A volta não conservou a introdução ou repetiu o prêmio")
    File.binwrite(PHASE,"DAYCARE_RETURN_APRON")
    legs << cross(scene,room,[3,12],route,[35,10],2)["steps"]
    legs << O.dry_walk(home)
    audit=O.autosave_audit
    walk=[$player.autosave_steps,$stats.distance_walked-distance,*audit.values_at(:steps,:walk)]
    saves=[$game_system.save_count-audit[:save_count],Dir.children(SaveData::SAVE_DIR).size]
    need(legs==[26,5,6,1,5,6,25] && O.position==home,
         "Deslocamento divergiu: trechos=#{legs.inspect} final=#{O.position.inspect}")
    need(walk==[74,74,74,74] && [audit[:thresholds],audit[:bumps],audit[:landings]]==[[],[],[]] &&
         saves==[0,0],"Passos/saves divergiram: passos=#{walk.inspect} saves=#{saves.inspect} " +
         "thresholds/bumps/landings=#{audit.values_at(:thresholds,:bumps,:landings).map(&:size).inspect}")
    need(native_daycare.equal?(care) && DayCare.instance_method(:update_on_step_taken)==native_step &&
         care.step_counter==(first_daycare_step+audit[:steps])%256,
         "Contador nativo da Creche: inicial=#{first_daycare_step} atual=#{care.step_counter} passos=#{audit[:steps]}")
    service_stats=[$stats.day_care_deposits,$stats.day_care_levels_gained]
    need(daycare_service_snapshot(care)==frozen_services && care.count==0 &&
         care.slots.none?(&:filled?) && care.egg_generated==false && service_stats==first_service_stats,
         "Serviço Day Care mudou além dos passos: preenchidos=#{care.count} ovo=#{care.egg_generated.inspect} " +
         "depósitos/níveis=#{service_stats.inspect}")
    held=$bag.quantity(:HM01)
    need($player.badges==badges && $player.party.empty? && $player.money==money && held==0 &&
         flags=={"ilex_passed"=>true,"route34_daycare_met"=>true},
         "Estado adicional mudou: insígnias_intactas=#{$player.badges==badges} " +
         "grupo=#{$player.party.size} dinheiro_intacto=#{$player.money==money} " +
         "HM01=#{held} flags=#{flags.keys.sort.inspect}")
    values=@intros.flatten.map { |v| v ? 1 : 0 }
    data=[initial,legs,[*into["touched"],*into["arrived"]],first_stance,values,
          [*out["touched"],*out["arrived"]],repeat_stance,O.position,
          [audit[:steps],$stats.distance_walked-distance,audit[:thresholds].size,Dir.children(SaveData::SAVE_DIR).size],
          [first_daycare_step,care.step_counter,care.count,care.egg_generated ? 1 : 0,*service_stats]]
    File.binwrite(result,(["JOHTO_R34_DAYCARE_RESULT_V2",token]+data.map { |row| row.join(",") }).join(LF)+LF)
  ensure
    @active=false
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
