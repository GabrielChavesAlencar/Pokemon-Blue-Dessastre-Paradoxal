# Hall approach, Kieran's rematch and investigation of the Dreaded Den.
module PaldeaKitakamiDen
  S=PaldeaKitakamiSigns
  A=S::A
  G=S::G
  F=S::F
  WIN="paldea.story.teal_mask.dreaded_den.kieran.v1".freeze
  VISIT="paldea.story.teal_mask.dreaded_den.visited.v1".freeze
  CASH={before:704,after:2904}.freeze
  TEAM={
    before:[
      [:POLIWAG,15,:WATERABSORB,[:WATERGUN,:POUND,:HAZE,:MUDSHOT].freeze].freeze,
      [:YANMA,16,:COMPOUNDEYES,[:QUICKATTACK,:AIRCUTTER,:SWIFT,:STRUGGLEBUG].freeze].freeze,
      [:FURRET,16,:RUNAWAY,[:DIG,:QUICKATTACK,:DEFENSECURL,:FURYSWIPES].freeze].freeze,
    ].freeze,
    after:[
      [:FURRET,62,:FRISK,[:QUICKATTACK,:DOUBLEEDGE,:AMNESIA,:DIG].freeze].freeze,
      [:YANMA,62,:COMPOUNDEYES,[:BUGBUZZ,:AIRCUTTER,:GIGADRAIN,:QUICKATTACK].freeze].freeze,
      [:POLIWHIRL,66,:WATERABSORB,[:LIQUIDATION,:HAZE,:TAKEDOWN,:BELLYDRUM].freeze].freeze,
    ].freeze,
  }.freeze

  def self.place?(kind,map,event,id,hero)
    row=BLUE_PALDEA_KITAKAMI_DEN[kind]
    return false unless row && map && hero
    mid,xy,label=row
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    S::S.study_ready?(global,bag) && S.duel?(global) && S.photos(global)==S::ORDER
  end

  def self.on_pass?(id,event,kind)
    global=$PokemonGlobal
    return false unless place?(kind,$game_map,event,id,$game_player) &&
                        !$game_temp.in_battle && !$game_temp.player_transferring
    case kind
    when :to_mountain then ready?(global,$bag)
    when :to_den then ready?(global,$bag) && A.current_state(global)[WIN]==true
    when :to_hall,:from_den then true
    else false
    end
  end

  def self.challenge(global:,map:,event:,id:,hero:,player:,bag:,still_here:,battle:)
    return :wrong_owner unless place?(:kieran,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag)
    before=A.current_state(global)
    return :already_done if before[WIN]==true
    return :busy if @engaged
    return :need_pokemon unless player && player.party.any? { |mon| mon.able? }
    profile=G.base_ending?(global) ? :after : :before
    money=player.money
    @engaged=true
    begin
      result=battle.call(profile,TEAM.fetch(profile))
      return :unfinished unless [1,2].include?(result) && before==A.current_state(global) &&
                                still_here.call && place?(:kieran,map,event,id,hero)
      if result==2
        player.heal_party if player.party.none? { |mon| mon.able? }
        return :lost
      end
      begin
        player.money=money+CASH.fetch(profile)
        global.instance_variable_set(A::STORE,before.merge(WIN=>true).freeze)
      rescue StandardError
        player.money=money
        return :unfinished
      end
      :won
    ensure
      @engaged=false
    end
  end

  def self.search(global:,map:,event:,id:,hero:,bag:,still_here:,present:)
    return :wrong_owner unless place?(:survey,map,event,id,hero) && still_here.call
    before=A.current_state(global)
    return :locked unless ready?(global,bag) && before[WIN]==true
    return :already_done if before[VISIT]==true
    return :declined unless present.call==true
    return :wrong_owner unless still_here.call && place?(:survey,map,event,id,hero) && before==A.current_state(global)
    global.instance_variable_set(A::STORE,before.merge(VISIT=>true).freeze)
    :recorded
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,id:id,event:event,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.on_kieran(id,event)
    res=challenge(**live(id,event),player:$player,battle:-> (profile,roster) {
      S.trainer_battle(profile,roster,version:1,
        prompt:"Kieran: E se a nossa batalha chamar a atenção do ogro? Vamos tentar antes de entrar.")
    })
    pbMessage("Kieran: Vamos olhar lá dentro.") if [:won,:already_done].include?(res)
    pbMessage("Kieran: Vou esperar aqui. Podemos tentar de novo quando você estiver pronto.") if res==:lost
    res
  end

  def self.on_survey(id,event)
    search(**live(id,event),present:-> {
      pbMessage("A gruta está vazia. Kieran sugere voltar ao salão para o Festival das Máscaras.")
      true
    })
  end
end
