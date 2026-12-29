# Native DBK Dynamax only in certified Galar leader/Champion Cup venues.
# The player still needs the Dynamax Band and a genuinely compatible Pokemon.
module MapIDGalarDynamax
  GYM_NAMES=%w[Milo Nessa Kabu Bea Allister Opal Gordie Melony Piers Raihan].freeze
  CUP_NAMES=(GYM_NAMES+%w[Hop Marnie Bede Leon]).freeze
  GMAX_ACES={"Kabu"=>:CENTISKORCH,"Bea"=>:MACHAMP,"Allister"=>:GENGAR,"Opal"=>:ALCREMIE,
    "Gordie"=>:COALOSSAL,"Melony"=>:LAPRAS,"Raihan"=>:DURALUDON,"Marnie"=>:GRIMMSNARL,
    "Bede"=>:HATTERENE,"Leon"=>:CHARIZARD}.freeze
  CUP_GMAX_ACES=GMAX_ACES.merge("Nessa"=>:DREDNAW).freeze
  VENUE_FLAGS={gym:"GalarGymBoss",cup:"GalarChampionCup"}.freeze
  def self.mark_venue(id,kind)
    return false unless (7000...8000).include?(id) && VENUE_FLAGS.key?(kind)
    m=GameData::MapMetadata.try_get(id)
    return false unless m && m.flags.is_a?(Array)
    m.flags.push(VENUE_FLAGS[kind],"PowerSpot").uniq!
    true
  end
  def self.region?
    s=$PokemonGlobal&.blue_regions
    s.is_a?(Hash) && s["current"]=="GALAR" && $game_map && (7000...8000).include?($game_map.map_id)
  end
  def self.venue
    return nil unless region?
    m=GameData::MapMetadata.try_get($game_map.map_id)
    return nil unless m
    return :cup if m.has_flag?(VENUE_FLAGS[:cup])
    return :gym if m.has_flag?(VENUE_FLAGS[:gym])
    nil
  end
  def self.qualify?(opponents)
    role=venue
    return nil unless role
    list=Array(opponents)
    return nil if list.empty? || list.any?{|t|!t.is_a?(NPCTrainer)}
    names=(role==:gym ? GYM_NAMES : CUP_NAMES)
    return nil unless list.all?{|t|names.include?(t.name) && t.trainer_type.to_s.match?(/\A(?:GALARIAN_SWSH_|BLUE_GALAR_)/)}
    role
  end
  def self.scoped?(battle)
    battle && [:gym,:cup].include?(battle.instance_variable_get(:@mapid_galar_dynamax_role))
  end
  def self.configure_ace(trainer,role)
    ace=trainer.party.last
    return false unless ace
    expected=(role==:cup ? CUP_GMAX_ACES : GMAX_ACES)[trainer.name]
    if expected==ace.species && ace.hasGigantamaxForm?
      ace.gmax_factor=true
    end
    # Actual trainer battle copies only. No changes to any saved player Pokemon.
    true
  end
  module NativeBattle
    def initialize(*args,**kw,&block)
      role=MapIDGalarDynamax.qualify?(args[4])
      @mapid_galar_dynamax_role=role
      Array(args[4]).each{|trainer|MapIDGalarDynamax.configure_ace(trainer,role)} if role
      super
      if role && @blue_mechanics.is_a?(Hash)
        @blue_mechanics=@blue_mechanics.merge("dynamax"=>true)
      end
    end
    def pbHasDynamaxBand?(idx)
      if MapIDGalarDynamax.scoped?(self) && trainerBattle? && !pbOwnedByPlayer?(idx) && !@battlers[idx].wild?
        return true
      end
      super
    end
  end
  module Battler
    def gmax?
      return super unless MapIDGalarDynamax.scoped?(@battle)
      # Advanced AI checks an obsolete graphics constant. Use the native actual
      # current form and its G-Max move, not the visual capability flag.
      !!(@pokemon && @pokemon.dynamax? && @pokemon.species_data.gmax_move)
    end
    def makeDynamax
      return super unless MapIDGalarDynamax.scoped?(@battle) && @pokemon
      base=@pokemon.form_simple
      expected=@pokemon.getGmaxForm if @pokemon.gmax_factor? && @pokemon.hasGigantamaxForm?
      result=super
      # Some legacy form callbacks replace the native Gmax model after DBK's
      # animation. Correct the actual Pokémon form, never just the move or icon.
      if expected && expected>0 && @pokemon.dynamax? && !@pokemon.gmax?
        data=GameData::Species.get_species_form(@pokemon.species,expected)
        if data && data.gmax_move && data.species==@pokemon.species
          @mapid_galar_gmax_base=base
          @pokemon.form_simple=expected
          self.form=expected
          pbUpdate(true)
          @battle.scene.pbChangePokemon(self,visiblePokemon)
        end
      end
      result
    end
    def unDynamax
      pkmn=@pokemon;base=@mapid_galar_gmax_base
      result=super
      if MapIDGalarDynamax.scoped?(@battle) && base && pkmn && !pkmn.dynamax? && pkmn.form_simple!=base
        pkmn.form_simple=base
        self.form=base
        pbUpdate(true)
        @battle.scene.pbChangePokemon(self,visiblePokemon)
      end
      @mapid_galar_gmax_base=nil
      result
    end
    def pbDynamaxAvailable?
      return super unless MapIDGalarDynamax.scoped?(@battle) && @battle.trainerBattle?
      side=idxOwnSide;owner=@battle.pbGetOwnerIndexFromBattlerIndex(@index)
      # Native DBK per-trainer one-use array is authoritative.
      return false if @battle.dynamax[side][owner]==-2
      true
    end
  end
  module AI
    def pbRegisterEnemySpecialAction(idx)
      return super unless MapIDGalarDynamax.scoped?(@battle)
      b=@battle.battlers[idx];return unless b && !b.fainted? && !@battle.pbOwnedByPlayer?(idx)
      return unless @battle.pbCanDynamax?(idx)
      _,last=@battle.pbTeamIndexRangeFromBattlerIndex(idx)
      # Keep Dynamax for the ace. If it fainted first, allow the last surviving Pokémon.
      if b.pokemonIndex==last-1 || @battle.pbAbleCount(idx)==1
        @battle.pbRegisterDynamax(idx)
      end
    end
  end
  def self.install!
    return true if @installed
    raise "Galar first gym not bound" unless MapIDGalarFirstGym.ready?
    raise "DBK Dynamax missing" unless Battle.method_defined?(:pbCanDynamax?) && Battle::Battler.method_defined?(:pbDynamaxAvailable?) && Pokemon.method_defined?(:hasGigantamaxForm?)
    raise "Dynamax Band missing" unless GameData::Item.get(:DYNAMAXBAND).has_flag?("DynamaxBand")
    raise "Milo venue missing" unless mark_venue(7108,:gym)
    Battle.prepend(NativeBattle)
    Battle::Battler.prepend(Battler)
    Battle::AI.prepend(AI)
    @installed=true
    Paldea02.note("MAPID_GALAR_DYNAMAX_READY")
    true
  end
  def self.ready?;@installed==true;end
  module Boot
    def note(message)
      r=super
      if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
        begin;MapIDGalarDynamax.install!;rescue StandardError,ScriptError=>e;warn("MAPID_GALAR_DYNAMAX_REFUSED #{e.class}: #{e.message}");end
      end
      r
    end
  end
end
Paldea02.singleton_class.prepend(MapIDGalarDynamax::Boot) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarDynamax::Boot)



