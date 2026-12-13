# frozen_string_literal: true
require_relative "alola_primary_v01_aether_rescue_labs"
module BlueAlolaV01AetherLabSearch
  B=BlueAlolaV01AetherRescueLabs
  D=B::F::D
  A=B::A
  X=B::X
  L=B::L
  W=D::W
  INV=B::INV
  FIELD=:@blue_alola_v01_aether_secret_lab_search
  HOOK=:blue_alola_v01_aether_secret_lab_battle
  ORDER=[:muk,:magneton,:porygon,:duo,:cosmog].freeze
  HAU=:ALOLAN_USUM_HAU
  MAN="NPC_USUM_Aether_Foundation_Employee_Man"
  WOMAN="NPC_USUM_Aether_Foundation_Employee_Woman"
  ACTORS={
    muk:[7,[10,8],[10,9],"Aether B2F: guarda oeste",MAN,"fight(:muk)"],
    magneton:[8,[20,8],[20,9],"Aether B2F: guarda central",MAN,"fight(:magneton)"],
    porygon:[9,[27,8],[27,9],"Aether B2F: guarda leste",MAN,"fight(:porygon)"],
    duo:[10,[36,34],[36,35],"Laboratório B: dupla Aether",MAN,"fight(:duo)"],
    employee:[11,[37,34],[37,35],"Laboratório B: segunda funcionária",WOMAN,"hint"],
    cosmog:[12,[43,28],[43,29],"Laboratório B: caderno de Cosmog","","read(:cosmog)"],
    research:[13,[44,36],[44,37],"Laboratório B: computador de pesquisa","","read(:research)"],
    restore:[14,[17,34],[17,35],"Laboratório A: Full Restore","Object ball","restore"],
  }.freeze
  TEAMS={
    muk: [[:MUK,1,41,0]],
    magneton: [[:MAGNETON,0,41,2]],
    porygon: [[:PORYGON2,0,41,2]],
    duo: [[:HUNTAIL,0,41,0],[:GOREBYSS,0,41,1]],
  }.freeze
  RAICHU={
    "ROWLET"=>[:RAICHU,1,42,0,:SURGESURFER,[:THUNDERBOLT,:QUICKATTACK,:PSYCHIC],nil],
    "LITTEN"=>[:RAICHU,1,42,0,:SURGESURFER,[:ELECTROBALL,:QUICKATTACK,:PSYCHIC],nil],
    "POPPLIO"=>[:RAICHU,1,42,0,:SURGESURFER,[:ELECTROBALL,:QUICKATTACK,:PSYCHIC],nil],
  }.freeze
  class << self
    attr_reader :outcome,:battle_key
    def active?; !!@battle_key; end
    def say(text); pbMessage(text.dup); end
    def state
      return nil unless B.state && B.state>=1
      raw=$PokemonGlobal.instance_variable_get(FIELD) || []
      return nil unless raw.is_a?(Array) && raw==raw.uniq && (raw-ORDER-[:research,:restore]).empty?
      main=raw.select { |k| ORDER.include?(k) }
      return nil unless main==ORDER.take(main.size) && (!raw.include?(:research) || main.include?(:duo)) &&
        (!raw.include?(:restore) || main.include?(:cosmog))
      raw
    end
    def record(before,key)
      $PokemonGlobal.instance_variable_set(FIELD,before+[key])
    end
    def documents_found?; state && state.include?(:cosmog); end
    def door_access?(key)
      row=state
      return false unless row
      case key
      when :to_a,:from_a then row.include?(:cosmog)
      when :to_b,:from_b then [:muk,:magneton,:porygon].all? { |k| row.include?(k) }
      else false
      end
    end
    def owns?(key)
      i,xy,stand,label,sprite,action=ACTORS.fetch(key)
      e=X.actor(6090,[48,41],i,xy,stand,8,"Alola V01: "+label)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherLabSearch.#{action}"],[]])
    end
    def employee_present?
      e=$game_map.events.fetch(11,nil)
      e && e.name=="Alola V01: Laboratório B: segunda funcionária" && [e.x,e.y]==[37,34] &&
        e.character_name==WOMAN &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherLabSearch.hint"],[]])
    end
    def hint
      say("Funcionária Aether: Ninguém está autorizado a ver as anotações.") if state && owns?(:employee)
    end
    def make_enemy(species,form,level,gender,type)
      return nil unless GameData::Species.exists?(species) && GameData::Species.get_species_form(species,form).form==form &&
        pbResolveBitmap("Graphics/Trainers/#{type}")
      unless GameData::TrainerType.exists?(type)
        GameData::TrainerType.register(id:type,real_name:"Fundação Aether",
          gender:(type==D::TYPE[:woman] ? 1 : 0),base_money:48,skill_level:48)
      end
      p=Pokemon.new(species,level)
      p.form=form if form!=0
      p.gender=gender if gender!=2
      p.reset_moves
      t=NPCTrainer.new("Funcionário Aether",type,0)
      t.party=[p]
      t.lose_text="A pesquisa é sigilosa!"
      t
    end
    def hau_raichu
      branch=BlueAlolaV01Route5Story.state
      spec=branch && RAICHU[branch["starter"]]
      return nil unless spec && GameData::TrainerType.exists?(HAU)
      W.build(spec)
    end
    def fight(key)
      armed=false
      @outcome=:blocked
      row=state
      return unless row && TEAMS.key?(key) && owns?(key)
      return @outcome=:already_won if row.include?(key)
      return unless ORDER.take(ORDER.index(key)).all? { |k| row.include?(k) }
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      duo=key==:duo
      return unless !duo || employee_present?
      foes=TEAMS.fetch(key).each_with_index.map do |row,i|
        make_enemy(*row,i==0 ? D::TYPE[:man] : D::TYPE[:woman])
      end
      return @outcome=:missing_catalog if foes.any?(&:nil?)
      old_partner=$PokemonGlobal.partner
      if duo
        raichu=hau_raichu
        return @outcome=:missing_catalog unless raichu
        hau=NPCTrainer.new("Hau",HAU,0)
        raichu.owner=Pokemon::Owner.new_from_trainer(hau)
        raichu.calc_stats
        say("Hau: Raichu e eu lutaremos com você.")
        $PokemonGlobal.partner=[HAU,"Hau",hau.id,[raichu]]
      end
      @battle_key=key
      armed=true
      stamp=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule(duo ? "2v2" : "single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(*foes)
      A.need(stamp==[d,true] && state==row && owns?(key),"B2F battle lost the actual guard")
      return @outcome=:retry if d==2
      A.need(d==1,"B2F battle must end with local native win")
      record(row,key)
      $game_self_switches[[6090,ACTORS[key][0],"A"]]=true
      $game_self_switches[[6090,11,"A"]]=true if duo
      $game_map.need_refresh=true
      @outcome=:won
    ensure
      if armed
        $PokemonGlobal.partner=old_partner
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle_key=nil
      end
    end
    def read(key)
      row=state
      @outcome=:blocked
      return unless row && row.include?(:duo) && [:cosmog,:research].include?(key) && owns?(key)
      return @outcome=:already_read if row.include?(key)
      if key==:cosmog
        say("As anotações ligam Cosmog às passagens entre mundos. Forçá-lo a abrir uma passagem pode colocá-lo em perigo.")
        say("Hau: É por isso que levaram Nebby. Vamos contar a Gladion e voltar ao térreo.")
      else
        say("O terminal lista observações sobre Ultra Beasts e sobre quem atravessou as passagens.")
      end
      record(row,key)
      @outcome=:read
    end
    def restore
      @outcome=:blocked
      row=state
      return unless row && row.include?(:cosmog) && owns?(:restore)
      return @outcome=:already_taken if row.include?(:restore)
      item=:FULLRESTORE
      return @outcome=:missing_catalog unless GameData::Item.exists?(item)
      before=INV.inventory
      unless $bag.can_add?(item,1) && pbItemBall(item,1)
        A.need(INV.inventory==before,"failed Full Restore pickup changed the bag")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==before.merge(item=>before.fetch(item,0)+1),"Full Restore duplicated")
      record(row,:restore)
      $game_self_switches[[6090,14,"A"]]=true
      $game_map.need_refresh=true
      @outcome=:obtained
    end
  end
end
