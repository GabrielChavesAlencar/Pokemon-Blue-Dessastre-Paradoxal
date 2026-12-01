# Source-backed static beasts and original project dialogue only.
load "Data/blue-johto-burned-b1f-helper.rb"
module JohtoBurnedB1FAwakeningCheck
  O=JohtoOpeningNativeCheck
  H=JohtoEcruteakBurnedVestibuleCheck
  PHASE="Data/blue-johto-azalea-phase.txt".freeze
  ECR="Data/blue-johto-r36-r37-ecruteak.rb".freeze
  LF=10.chr.freeze
  WIN="burned_tower_rival_defeated".freeze
  AWAKEN="burned_tower_beasts_awakened".freeze
  CALL="BlueJohtoEcruteak.legendary_awakening".freeze
  HIDE='[3,4,5].each { |id| $game_self_switches[[$game_map.map_id,id,"A"]]=true }; $game_map.need_refresh=true'.freeze
  ACTORS=[[3,14,14,"RAIKOU"],[4,16,14,"ENTEI"],[5,15,16,"SUICUNE"]].freeze
  MSG="Tres Pokemon misteriosos despertaram e desapareceram.".freeze

  module Witness
    def legendary_awakening
      result=super
      JohtoBurnedB1FAwakeningCheck.note(result)
      result
    end
    def pbMessage(message,*args)
      JohtoBurnedB1FAwakeningCheck.message(message,args)
      nil
    end
  end

  def self.need(ok,msg); O.require!(ok,"Burned Tower despertar QA: #{msg}"); end
  def self.note(result); @calls << result; end
  def self.message(text,args)
    need(text==MSG && args.empty?,"Diálogo diferente do original")
    @messages<<text
  end
  def self.phase(text); File.binwrite(PHASE,text); end

  def self.decode(raw)
    lines=raw.split(LF,-1)
    need(raw.bytesize<=240 && lines.size==4 && lines[0]=="JOHTO_BURNED_AWAKENING_CONFIG_V1" &&
         lines[3]=="" && lines[1].bytesize==24 && lines[1].delete("0123456789abcdef").empty?,"Wire inválido")
    ids=O.integers(lines[2],3)
    need(ids.uniq.size==3 && ids.all? { |n| (800...1000).cover?(n) },"IDs fora da fixture")
    [lines[1],ids]
  end

  def self.actors(id,hidden)
    rows=ACTORS.map do |i,x,y,name|
      e=$game_map.events.fetch(i)
      path="Followers/#{name}"
      need([e.x,e.y,e.trigger]==[x,y,0] && e.list.map(&:code)==[0] &&
           e.character_name==(hidden ? "" : path) &&
           ($game_self_switches[[id,i,"A"]]==true)==hidden,
           "Ator original #{name} ausente/móvel ou página inesperada")
      unless hidden
        need(e.direction==2 && e.character_hue==0 && e.instance_variable_get(:@move_type)==0,
             "Pose estática de QA divergiu")
        bm=AnimatedBitmap.new("Graphics/Characters/"+path)
        need([bm.width,bm.height]==[256,256],"Motor não carregou sprite nativo #{name}")
        bm.dispose
      end
      e.character_name.empty? ? 0 : 1
    end
    rows.sum
  end

  def self.touch(id,phase_name,expect)
    phase(phase_name)
    e=$game_map.events.fetch(2)
    need(e.trigger==1 && e.through && e.list.map(&:code)==[111,355,0,412,0] &&
         e.list[0].parameters==[12,CALL] && e.list[1].parameters==[HIDE],
         "Soleira não usa o roteiro original no ramo de sucesso")
    count=@calls.size
    steps=H.step_check(4,[id,20,17])
    H.interpret_without_transfer(e)
    need(@calls.size==count+1 && @calls.last==expect && O.position==[id,20,17],
         "Pisada não chamou o roteiro uma vez sem transferência")
    $game_map.refresh if expect # Engine's normal map refresh, not an injected page or switch.
    [steps,[*O.position,(expect ? 1 : 0),@messages.size,actors(id,@messages.size==1)]]
  end

  def self.run(cfg,result)
    token,(_city,top,down)=decode(File.binread(cfg,241))
    home=[down,21,17]; upstairs=[top,23,16]
    phase("BURNED_B1F_BEASTS_PHYSICAL_REFUSAL")
    need([$data_system.start_map_id,$data_system.start_x,$data_system.start_y]==home &&
         !defined?(BlueRegions) && !defined?(BlueJohtoEcruteak) && !$DEBUG,"Spawn/roteiro fora da revisão")
    %w[registry regions pilot].each { |n| load "Data/blue-johto-well-#{n}.rb" }
    load ECR
    story=BlueJohtoEcruteak
    original=story.method(:legendary_awakening)
    rival=story.method(:tower_rival)
    need([original,rival].all? { |m| File.realpath(m.source_location.first)==File.realpath(ECR) },
         "Despertar ou rival não vem do roteiro exato")
    story.singleton_class.prepend(Witness)
    need(original==story.method(:legendary_awakening).super_method && story.method(:tower_rival)==rival,
         "Instrumentação substituiu roteiro ou rival")
    music=EventHandlers.remove(:on_enter_map,:blue_johto_battle_music)
    need(music.is_a?(Proc) && File.basename(music.source_location[0])=="blue-johto-well-pilot.rb" &&
         !Object.ancestors.include?(BlueJohtoPilot::BattleMusic),"Música opcional fora da revisão")
    O.start_new
    need(O.position==home && $PokemonGlobal.blue_regions.nil? && Dir.empty?(SaveData::SAVE_DIR) &&
         $player.party.empty? && ($player.autosave_steps||0)==0 && !$game_switches[96] &&
         !File.exist?(story::READY_FILE),"Fixture não começou isolada")
    $PokemonGlobal.blue_regions=BlueRegions.new_state("JOHTO")
    flags=story.progress
    need(flags.empty?,"Progresso prévio inesperado")
    flags.merge!("ecruteak_visited"=>true,"burned_tower_entered"=>true)
    base=flags.dup
    bag=Marshal.dump($bag); switches=Marshal.dump($game_switches)
    badges=$player.badges.dup; cash=$player.money; distance=$stats.distance_walked
    @calls=[]; @messages=[]
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    O.begin_autosave_audit(0)
    need([$game_map.width,$game_map.height]==[25,19] && $map_factory.maps.compact.map(&:map_id)==[down] &&
         $game_map.events.keys.sort==(1..5).to_a && actors(down,false)==3,"B1F fora do recorte")
    need($game_self_switches.instance_variable_get(:@data)=={},"Self-switch inicial contaminado")
    O.on_foot!
    step,denied=touch(down,"BURNED_B1F_BEASTS_PHYSICAL_REFUSAL",false)
    need(flags==base && @messages.empty?,"Despertou antes do resultado de Silver")
    legs=[step,H.step_check(6,home)]

    flags[WIN]=true # Only the exact, already verified V27.1 native battle result.
    expect=base.merge(WIN=>true,AWAKEN=>true)
    step,accepted=touch(down,"BURNED_B1F_BEASTS_ORIGINAL_AWAKENING",true)
    need(flags==expect && @messages==[MSG] && !$game_player.passable?(20,17,4) &&
         !$game_player.passable?(20,17,8) && !$game_map.passable?(23,15,0,$game_player),
         "Cena mudou história não autorizada ou liberou outro caminho")
    legs.concat([step,H.step_check(6,home)])
    step,repeated=touch(down,"BURNED_B1F_BEASTS_NO_DUPLICATE",false)
    need(flags==expect && @messages==[MSG] && @calls==[false,true,false],"Cena original se repetiu")
    legs<<step

    phase("BURNED_B1F_BEASTS_NATIVE_RETURN")
    ret=$game_map.events.fetch(1)
    need(ret.list.map(&:code)==[201,0] && ret.list.first.parameters==[0,top,23,16,6,0],"Retorno original V28 mudou")
    out=O.cross(scene,{"source"=>down,"event"=>1,"threshold"=>[23,16],"destination"=>top,"arrival"=>[23,16]},dry:true)
    legs<<out["steps"]
    audit=O.autosave_audit
    need(legs==[1,1,1,1,1,4] && [audit[:steps],audit[:walk],$stats.distance_walked-distance,$player.autosave_steps]==[9]*4 &&
         [audit[:thresholds],audit[:landings],audit[:bumps]]==[[],[],[]],"Passos nativos não batem")
    need(O.position==upstairs && $game_player.direction==6 && flags==expect && !story.fog_earned? &&
         story.method(:tower_rival)==rival && Marshal.dump($bag)==bag && Marshal.dump($game_switches)==switches &&
         $player.badges==badges && $player.money==cash && $player.party.empty? && Dir.empty?(SaveData::SAVE_DIR) &&
         $game_system.save_count==audit[:save_count],"Retorno alterou rival, Fog, prêmio, perfil ou save")
    local=ACTORS.to_h { |i,| [[down,i,"A"],true] }
    need($game_self_switches.instance_variable_get(:@data)==local,"Outro self-switch foi alterado")
    O.on_foot!
    data=[home,legs,denied,accepted,repeated,[*out["touched"],*out["arrived"]],O.position,
          [audit[:steps],audit[:walk],Dir.children(SaveData::SAVE_DIR).size]]
    File.binwrite(result,(["JOHTO_BURNED_AWAKENING_RESULT_V1",token]+data.map { |r| r.join(",") }).join(LF)+LF)
  ensure
    O.instance_variable_set(:@autosave_audit,nil)
    scene.dispose if scene
  end
end
