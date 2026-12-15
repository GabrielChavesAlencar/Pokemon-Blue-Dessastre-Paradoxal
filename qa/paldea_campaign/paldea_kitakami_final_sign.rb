# Third fieldwork board. Transfers rely on two overlapping artwork road edges.
module PaldeaKitakamiFinalSign
  F=PaldeaKitakamiFestival
  D=F::D
  S=D::S
  A=S::A
  KEY="paldea.story.teal_mask.final_board.v1".freeze
  STAGES=[:hint,:duel,:photo,:rest].freeze
  PORTALS=[:to_fields,:from_fields,:to_paradise,:from_paradise].freeze
  CASH={before:1100,after:2948}.freeze
  TEAM={
    before:[
      [:YANMA,22,:COMPOUNDEYES,[:QUICKATTACK,:AIRCUTTER,:SWIFT,:STRUGGLEBUG].freeze].freeze,
      [:POLIWHIRL,22,:WATERABSORB,[:WATERPULSE,:TAKEDOWN,:MUDSHOT,:HAZE].freeze].freeze,
      [:FURRET,23,:RUNAWAY,[:TAKEDOWN,:DIG,:BABYDOLLEYES,:SLASH].freeze].freeze,
      [:DIPPLIN,25,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DOUBLEHIT,:DRAGONBREATH,:DEFENSECURL].freeze].freeze,
    ].freeze,
    after:[
      [:YANMA,64,:COMPOUNDEYES,[:BUGBUZZ,:AIRCUTTER,:GIGADRAIN,:QUICKATTACK].freeze].freeze,
      [:FURRET,64,:FRISK,[:SUCKERPUNCH,:DOUBLEEDGE,:TIDYUP,:SUPERFANG].freeze].freeze,
      [:POLIWRATH,66,:WATERABSORB,[:HYDROPUMP,:HAZE,:BRICKBREAK,:EARTHPOWER].freeze].freeze,
      [:DIPPLIN,67,:SUPERSWEETSYRUP,[:SYRUPBOMB,:DRAGONPULSE,:ENERGYBALL,:DOUBLEHIT].freeze].freeze,
    ].freeze,
  }.freeze

  def self.phase(global)
    v=A.current_state(global)[KEY]
    raise ArgumentError,"Invalid third board phase" unless v.nil? || STAGES.include?(v)
    v
  end

  def self.place?(kind,map,event,id,hero)
    spec=BLUE_PALDEA_KITAKAMI_FINAL_SIGN[kind]
    return false unless spec && hero && map
    mid,xy,label=spec
    map.map_id==mid && [hero.x,hero.y]==xy && D::F.owner?(map,event,id,label)
  end

  def self.ready?(global,bag)
    F.phase(global)==:grandpa && D.ready?(global,bag)
  end

  def self.record(global,before,step)
    return false unless A.current_state(global)==before
    global.instance_variable_set(A::STORE,before.merge(KEY=>step).freeze)
    true
  end

  def self.transfer(kind,global:,map:,event:,id:,hero:,bag:,still_here:)
    return false unless PORTALS.include?(kind) && still_here.call && place?(kind,map,event,id,hero)
    return true if [:from_fields,:from_paradise].include?(kind)
    ready?(global,bag) && !!phase(global)
  end

  def self.progress(kind,global:,map:,event:,id:,hero:,bag:,still_here:,present:,healer:nil)
    valid=-> {
      case kind
      when :hint then S.place?(:kieran,map,event,id,hero)
      when :rest then S::S.owner?(map,event,id,hero)
      when :photo then place?(:photo,map,event,id,hero)
      else false
      end
    }
    return :wrong_owner unless valid.call && still_here.call
    return :locked unless ready?(global,bag)
    prior={hint:nil,photo: :duel,rest: :photo}.fetch(kind)
    return :locked unless phase(global)==prior
    before=A.current_state(global)
    return :declined unless present.call(kind)==true
    return :wrong_owner unless valid.call && still_here.call && A.current_state(global)==before
    if kind==:rest
      return :locked unless healer
      healer.call
    end
    record(global,before,kind) ? kind : :wrong_owner
  end

  def self.challenge(global:,map:,event:,id:,hero:,bag:,still_here:,player:,battle:)
    return :wrong_owner unless place?(:kieran,map,event,id,hero) && still_here.call
    return :locked unless ready?(global,bag) && phase(global)==:hint
    return :busy if @active
    return :need_party unless player && player.party.any?(&:able?)
    @active=true
    before=A.current_state(global)
    begin
      profile=D::G.base_ending?(global) ? :after : :before
      money=player.money
      verdict=battle.call(profile,TEAM.fetch(profile))
      return :unfinished unless [1,2].include?(verdict) && still_here.call && A.current_state(global)==before
      if verdict==2
        player.heal_party if player.party.none?(&:able?)
        return :lost
      end
      begin
        player.money=money+CASH.fetch(profile)
        return :duel if record(global,before,:duel)
      rescue StandardError
        player.money=money
        raise
      end
      player.money=money
      :unfinished
    ensure
      @active=false
    end
  end

  def self.live(id,event)
    map=$game_map
    {global:$PokemonGlobal,map:map,event:event,id:id,hero:$game_player,bag:$bag,
     still_here:-> { $game_map.equal?(map) && !$game_temp.in_battle && !$game_temp.player_transferring }}
  end

  def self.pass?(id,event,kind); transfer(kind,**live(id,event)); end

  def self.story(id,event,kind)
    progress(kind,**live(id,event),healer:-> { $player.heal_party },present:-> (step) {
      case step
      when :hint
        pbMessage("Kieran: Vamos terminar a tarefa. Vá a oeste pelos pomares, atravesse os Campos Tristões e me encontre em Paradise Barrens.")
        true
      when :photo then pbConfirmMessage("Registrar a terceira placa com o Roto-Stick?")
      when :rest then pbConfirmMessage("Responsável: Terminou as três fotos! Quer descansar no Centro?")
      else false
      end
    })
  end

  def self.battle_here(id,event)
    result=challenge(**live(id,event),player:$player,battle:-> (profile,roster) {
      S.trainer_battle(profile,roster,version:2,prompt:"Kieran: Eu já conhecia as lendas sobre o ogro. Quero batalhar antes da foto.")
    })
    pbMessage("Kieran: Podemos tirar a última foto agora.") if result==:duel
    result
  end
end
