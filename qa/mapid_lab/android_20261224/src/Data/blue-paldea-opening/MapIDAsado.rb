# Quaking Earth quest, owned by the two Asado sites (not a generic battle override).
# Retail battle references: https://www.youtube.com/watch?v=w_cU9kzJ1M4
# and https://www.youtube.com/watch?v=fEXTn3Q5OKw .
module PaldeaAsadoTitan
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  MAP=8034
  KEY="paldea.path_of_legends.asado.v1".freeze
  STEPS={first:nil,pursuit: :pursuit,meal: :herba_room}.freeze
  STATES=[:pursuit,:herba_room,:complete].freeze
  LABELS={first:"Paldea: Quaking Earth Titan at Asado [QA]",
          pursuit:"Paldea: Quaking Earth Titan with Arven [QA]",
          enter:"Paldea: Sour Herba chamber entrance [QA]",
          leave:"Paldea: Sour Herba chamber return [QA]",
          meal:"Paldea: Arven shares the Sour Herba Mystica [QA]"}.freeze
  ROSTER={
    Scarlet: [:GREAT_TUSK,:PROTOSYNTHESIS,[:RAPIDSPIN,:BRICKBREAK,:KNOCKOFF,:STOMPINGTANTRUM].freeze,:KORAIDON].freeze,
    Violet: [:IRON_TREADS,:QUARKDRIVE,[:RAPIDSPIN,:IRONHEAD,:KNOCKOFF,:STOMPINGTANTRUM].freeze,:MIRAIDON].freeze,
  }.freeze
  PARTNER=[:SCOVILLAIN,:CHLOROPHYLL,[:FIREFANG,:RAZORLEAF,:SCARYFACE,:HEADBUTT].freeze].freeze

  POSITIONS={first:[3,50,29,50,30],pursuit:[4,37,28,37,29],meal:[5,102,13,102,14],
             enter:[6,34,27,34,28],leave:[7,101,21,101,20]}.transform_values(&:freeze).freeze
  def self.refresh
    return unless $game_map&.map_id==MAP && $PokemonGlobal
    current=stage($PokemonGlobal)
    STEPS.each do |key,step|
      id=POSITIONS.fetch(key).first
      event=$game_map.events[id]
      next unless event && F.owner?($game_map,event,id,LABELS.fetch(key))
      $game_self_switches[[MAP,id,"B"]]=H.briefed?($PokemonGlobal) && current==step
    end
    $game_map.need_refresh=true
  end

  def self.stage(world)
    state=A.current_state(world)[KEY]
    raise ArgumentError,"Invalid Asado Titan progress" unless state.nil? || STATES.include?(state)
    state
  end

  def self.edition(world)
    PaldeaKlawfNative.edition(world)
  end

  def self.access?(world)
    H.briefed?(world) && [:herba_room,:complete].include?(stage(world))
  end

  def self.glide_receipt?(world)
    H.briefed?(world) && stage(world)==:complete
  end

  def self.run(global:,map:,event:,id:,step:,edition:,battle:,feed:,heal:)
    return :wrong_owner unless STEPS.key?(step) && map && map.map_id==MAP && F.owner?(map,event,id,LABELS.fetch(step))
    return :briefing_required unless H.briefed?(global)
    row=ROSTER[edition]
    return :bad_edition unless row
    current=stage(global)
    return :already_done if current==:complete || (step==:first && current) ||
      (step==:pursuit && current==:herba_room)
    return :earlier_phase_required unless current==STEPS.fetch(step)
    return :busy if @running
    @running=true
    begin
      before=A.current_state(global)
      if step==:meal
        result=feed.call(row[3])
        after=:complete
        return :unfinished unless result==true
      else
        result=battle.call(step,row)
        return :unfinished unless A.current_state(global)==before
        if result==2
          heal.call
          return :lost_retry
        end
        return :unfinished unless result==1
        after=step==:first ? :pursuit : :herba_room
      end
      return :unfinished unless A.current_state(global)==before
      global.instance_variable_set(A::STORE,before.merge(KEY=>after).freeze)
      after
    ensure
      @running=false
    end
  end

  def self.first_battle_titan?(pokemon)
    @active==:first && pokemon && pokemon.equal?(@first_titan) &&
      ROSTER.values.any? { |row| [row[0],row[0].to_s.delete("_").to_sym].include?(pokemon.species) }
  end

  module Retreat
    def pbJudge
      super
      return unless @decision==0
      team=pbParty(1).compact
      return unless team.length==1 && PaldeaAsadoTitan.first_battle_titan?(team[0])
      monster=team[0]
      @decision=1 if monster.hp>0 && monster.hp*10<=monster.totalhp
    end
  end

  def self.make(species,ability,moves,level)
    # The exact donor may normalize either Paradox species name. Never use a different species.
    species=[species,species.to_s.delete("_").to_sym].find { |id| GameData::Species.exists?(id) }
    return nil unless species && GameData::Ability.exists?(ability) && moves.all? { |id| GameData::Move.exists?(id) }
    monster=Pokemon.new(species,level)
    monster.ability=ability
    monster.moves.clear
    moves.each { |move| monster.learn_move(move) }
    monster if monster.ability_id==ability && monster.moves.map(&:id)==moves
  end

  def self.arven
    id=PaldeaOpeningArven::TYPE
    return nil unless PaldeaOpeningLighthouse.register_arven(GameData::TrainerType,->(kind) {
      pbResolveBitmap("Graphics/Trainers/#{kind}") && pbResolveBitmap("Graphics/Characters/trainer_#{kind}")
    })
    return nil unless GameData::TrainerType.exists?(id) && GameData::TrainerType.back_sprite_filename(id)
    monster=make(*PARTNER,44)
    return nil unless monster
    npc=NPCTrainer.new("Arven",id)
    npc.party=[monster]
    monster.gender=1
    monster.owner=Pokemon::Owner.new_from_trainer(npc)
    [id,"Arven",npc.id,npc.party]
  end

  def self.native(step,row)
    return nil unless [:first,:pursuit].include?(step) && H.briefed?($PokemonGlobal) &&
      $game_map&.map_id==MAP && stage($PokemonGlobal)==STEPS.fetch(step) && row==ROSTER[edition($PokemonGlobal)]
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty? || $PokemonGlobal.partner
    titan=make(*row.take(3),45)
    return nil unless titan
    expected=row.equal?(ROSTER[:Scarlet]) ? [:GROUND,:FIGHTING] : [:GROUND,:STEEL]
    return nil unless titan.types.sort==expected.sort
    partner=nil
    if step==:pursuit
      partner=arven
      return nil unless partner
      hp=titan.totalhp*2
      titan.instance_variable_set(:@totalhp,hp)
      titan.hp=hp
      return nil unless titan.hp==hp && titan.totalhp==hp
    end
    Battle.prepend(Retreat) unless Battle.ancestors.include?(Retreat)
    begin
      @active=step
      @first_titan=titan if step==:first
      $PokemonGlobal.partner=partner
      setBattleRule(partner ? "2v1" : "single")
      %w[canLose cannotRun disablePokeBalls].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      MapIDPaldeaTitan.start(titan)
    ensure
      @active=nil
      @first_titan=nil
      $PokemonGlobal.partner=nil if $PokemonGlobal.partner.equal?(partner)
      $game_temp.clear_battle_rules
    end
  end

  def self.at?(id,event,key,x,y)
    return false unless $game_map&.map_id==MAP && F.owner?($game_map,event,id,LABELS.fetch(key))
    signed=POSITIONS[key]
    signed && signed==[id,event.x,event.y,x,y] && [$game_player.x,$game_player.y]==[x,y] &&
      {[0,1]=>2,[-1,0]=>4,[1,0]=>6,[0,-1]=>8}[[event.x-x,event.y-y]]==$game_player.direction
  end

  def self.guard?(id,event,key,x,y)
    (key==:leave || (key==:enter && access?($PokemonGlobal))) && at?(id,event,key,x,y)
  end

  def self.action(id,event,key,x,y)
    return unless STEPS.key?(key) && at?(id,event,key,x,y)
    result=run(global:$PokemonGlobal,map:$game_map,event:event,id:id,step:key,
      edition:edition($PokemonGlobal),battle:method(:native),heal:-> { $player.heal_party },
      feed:->(mount) {
        name=mount==:KORAIDON ? "Koraidon" : "Miraidon"
        next false if pbMessage("Arven: Quer dividir este sanduíche de Erva Mística Ácida com #{name}?",["Sim","Agora não"],2)!=0
        pbMessage("#{name} come um pedaço. Arven guarda outro para Mabosstiff.")
        true
      })
    refresh
    case result
    when :pursuit then pbMessage("O Titã recuou para as rochas. Siga-o pelo deserto!")
    when :herba_room then pbMessage("Arven: Finalmente! A entrada da câmara ficou livre.")
    when :lost_retry then pbMessage("Arven: Recupere sua equipe. Podemos voltar e tentar de novo.")
    when :earlier_phase_required then pbMessage("Ainda há sinais do Titã em outra parte do deserto.")
    end
  end
end


EventHandlers.add(:on_enter_map,:mapid_asado_titan,proc { |_old| PaldeaAsadoTitan.refresh })
