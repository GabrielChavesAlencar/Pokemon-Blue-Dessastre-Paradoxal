# Main Galar postgame and separate same-site complementary legendary revisit.
# Dormant until certified native scene/battle/capture adapters are supplied.
module BlueGalarPostgameStory
  KEY=:@blue_galar_postgame_v1
  TITLE={sword: :ZACIAN,shield: :ZAMAZENTA}.freeze
  OPPOSITE={ZACIAN: :ZAMAZENTA,ZAMAZENTA: :ZACIAN}.freeze
  FIRST={turffield: :TSAREENA,hulbury: :GYARADOS,motostoke: :TORKOAL}.freeze
  SECOND_SHARED={hammerlocke: :HAXORUS}.freeze
  SECOND_VARIANT={sword:{stow: :CONKELDURR,circhester: :GIGALITH},
                  shield:{stow: :DUSKNOIR,circhester: :FROSLASS}}.transform_values(&:freeze).freeze
  WEALD=7022
  LAB=7024
  PLANT=7035

  def self.bind(owner:,edition:,champion:,summit:,witness:,owns:)
    return nil unless TITLE.key?(edition) && summit.is_a?(Hash) &&
      summit.keys.sort==[:anchor,:digest,:map_id] && summit[:map_id].is_a?(Integer) &&
      summit[:map_id].between?(7000,7999) && summit[:digest].is_a?(String) &&
      summit[:digest].match?(/\A[a-f0-9]{64}\z/) && [owner,champion,witness,owns].all?{|fn|fn.is_a?(Proc)} &&
      summit[:anchor].is_a?(Array) && summit[:anchor].length==2 &&
      summit[:anchor].all?{|v|v.is_a?(Integer)&&v>=0}
    locked={map_id:summit[:map_id],digest:summit[:digest].dup.freeze,anchor:summit[:anchor].dup.freeze}.freeze
    Story.new(owner,edition,champion,locked,witness,owns)
  end

  class Story
    def initialize(owner,edition,champion,summit,witness,owns)
      @owner,@edition,@champion,@summit,@verify,@owns=owner,edition,champion,summit,witness,owns
    end
    def event(tag,witness)
      who=identity
      row=who && state(who)
      return false unless row && witness.is_a?(Hash) && witness.values_at(:owner,:starter)==who[2,2] &&
        $game_map && witness[:map_id]==$game_map.map_id && @verify.call(tag,witness,who,@summit)==true &&
        identity==who && state(who)==row
      case tag
      when :weald_hop
        return false if row[:weald_hop] || witness[:map_id]!=WEALD || !real_win?(witness,:weald_hop)
        write(who,row,weald_hop:true)
      when :weald_brother
        return false unless row[:weald_hop] && !row[:brother] && witness[:map_id]==WEALD &&
          real_win?(witness,@edition==:sword ? :sordward_weald : :shielbert_weald)
        write(who,row,brother:true)
      when :first_stadium
        next_outbreak(who,row,witness,:first,FIRST,row[:brother])
      when :lab_pair
        role=lab_pair_role
        return false unless role && witness[:map_id]==LAB && real_win?(witness,role) && witness[:hop_is_native_ally]==true
        write(who,row,lab:true)
      when :second_stadium
        next_outbreak(who,row,witness,:second,SECOND_SHARED.merge(SECOND_VARIANT.fetch(@edition)),row[:lab])
      when :ballonlea_bede
        role=ballonlea_bede_role
        return false unless role && real_win?(witness,role)
        write(who,row,bede:true)
      when :plant_brother
        role=plant_brother_role
        return false unless role && witness[:map_id]==PLANT && real_win?(witness,role)
        write(who,row,plant:true)
      when :calm_opposite
        return false unless row[:plant] && !row[:calm] && at_site?(witness) &&
          witness[:species]==OPPOSITE.fetch(TITLE.fetch(@edition)) &&
          witness[:native_wild_win]==true && witness[:stock_capture]==false
        write(who,row,calm:true)
      when :primary_catch
        return false unless row[:calm] && row[:primary].nil? && at_site?(witness)
        record_capture(who,row,witness,TITLE.fetch(@edition),:primary)
      when :weald_hop_final
        return false unless row[:primary] && !row[:conclude] && witness[:map_id]==WEALD &&
          real_win?(witness,:weald_hop_final)
        write(who,row,conclude:true)
      when :summit_revisit
        return false unless row[:conclude] && row[:primary] && !row[:revisited] &&
          at_site?(witness) && witness[:native_return_after_leaving]==true
        write(who,row,revisited:true)
      when :complement_catch
        return false unless row[:revisited] && row[:complement].nil? && at_site?(witness)
        record_capture(who,row,witness,OPPOSITE.fetch(TITLE.fetch(@edition)),:complement)
      else
        false
      end
    end

    # One late altar is reused for the opening rematch, that edition's
    # brother, and the last Hop fight after the title-legendary capture.
    def weald_postgame_contact
      who=identity
      row=who && state(who)
      return nil unless row
      return [:weald_hop,:weald_hop].freeze unless row[:weald_hop]
      return [:weald_brother,(@edition==:sword ? :sordward_weald : :shielbert_weald)].freeze unless row[:brother]
      return [:weald_hop_final,:weald_hop_final].freeze if row[:primary]&&!row[:conclude]
      nil
    end

    def second_stadium_outbreak(site)
      who=identity
      row=who && state(who)
      return nil unless row && row[:lab] && !row[:second].include?(site)
      species=SECOND_SHARED.merge(SECOND_VARIANT.fetch(@edition))[site]
      species && [@edition,species].freeze
    end

    def first_stadium_species(site)
      who=identity
      row=who && state(who)
      row && row[:brother] && !row[:first].include?(site) ? FIRST[site] : nil
    end

    def ballonlea_bede_role
      who=identity
      row=who && state(who)
      row && row[:lab] && !row[:bede] ? :ballonlea_postgame_bede : nil
    end

    def lab_pair_role
      who=identity
      row=who && state(who)
      row && row[:first]==FIRST.keys.sort && !row[:lab] ? :wedgehurst_two_brothers : nil
    end

    def plant_brother_role
      who=identity
      row=who && state(who)
      required=(SECOND_SHARED.keys+SECOND_VARIANT.fetch(@edition).keys).sort
      return nil unless row&&row[:bede]&&row[:second]==required&&!row[:plant]
      @edition==:sword ? :shielbert_plant : :sordward_plant
    end

    def complement_available?
      who=identity
      row=who && state(who)
      row && row[:revisited] && row[:complement].nil? && $game_map &&
        $game_map.map_id==@summit[:map_id]
    end

    private
    def real_win?(witness,role)
      witness[:native_trainer_battle]==true && witness[:result]==1 && witness[:role]==role
    end

    def next_outbreak(who,row,witness,key,table,after)
      spot=witness[:stadium]
      return false unless after && table.key?(spot) && !row[key].include?(spot) &&
        witness[:species]==table.fetch(spot) && witness[:native_dynamax_outbreak]==true && witness[:result]==1
      write(who,row,**{key=>(row[key]+[spot]).sort.freeze})
    end

    def at_site?(witness)
      witness[:map_id]==@summit[:map_id] && witness[:anchor]==@summit[:anchor] &&
        witness[:site_digest]==@summit[:digest]
    end

    def record_capture(who,row,witness,wanted,field)
      id=witness[:personal_id]
      return false unless witness[:species]==wanted && witness[:stock_capture]==true &&
        witness[:caught_here_after_normal_battle]==true && id.is_a?(Integer)&&id>=0 &&
        (!row[:primary]||row[:primary][:id]!=id) && @owns.call(who[1],wanted,id)==true
      write(who,row,**{field=>{species:wanted,id:id}.freeze})
    end

    def identity
      i=@owner.call
      return nil unless i.is_a?(Array)&&i.length==4&&i[0]&&i[1]&&i[0].equal?($PokemonGlobal)&&
        i[1].equal?($player)&&$player.id==i[2]&&i[3].is_a?(Integer)&&@champion.call(i[0])==true
      i
    end

    def state(who)
      base={schema:1,owner:who[2],starter:who[3],edition:@edition,site:@summit[:digest],weald_hop:false,
            brother:false,first:[].freeze,lab:false,second:[].freeze,bede:false,plant:false,
            calm:false,primary:nil,conclude:false,revisited:false,complement:nil}.freeze
      return base unless who[0].instance_variable_defined?(KEY)
      row=who[0].instance_variable_get(KEY)
      return nil unless row.is_a?(Hash)&&row.keys.sort==base.keys.sort &&
        row.values_at(:schema,:owner,:starter,:edition,:site)==base.values_at(:schema,:owner,:starter,:edition,:site) &&
        [:weald_hop,:brother,:lab,:bede,:plant,:calm,:conclude,:revisited].all?{|k|row[k]==true||row[k]==false}
      first=row[:first]
      second=row[:second]
      later=(SECOND_SHARED.keys+SECOND_VARIANT.fetch(@edition).keys).sort
      return nil unless first.is_a?(Array)&&first.uniq==first&&(first-FIRST.keys).empty? &&
        second.is_a?(Array)&&second.uniq==second&&(second-later).empty? &&
        (!row[:brother]||row[:weald_hop]) && (first.empty?||row[:brother]) &&
        (!row[:lab]||first.sort==FIRST.keys.sort) && ((second.empty?&&!row[:bede])||row[:lab]) &&
        (!row[:plant]||(row[:bede]&&second.sort==later)) && (!row[:calm]||row[:plant]) &&
        (!row[:primary]||(row[:calm]&&capture?(row[:primary],TITLE.fetch(@edition)))) &&
        (!row[:conclude]||row[:primary]) && (!row[:revisited]||row[:conclude]) &&
        (!row[:complement]||(row[:revisited]&&capture?(row[:complement],OPPOSITE.fetch(TITLE.fetch(@edition)))&&
             row[:complement][:id]!=row[:primary][:id]))
      row
    end
    def capture?(row,species)
      row.is_a?(Hash)&&row.keys.sort==[:id,:species]&&row[:species]==species&&
        row[:id].is_a?(Integer)&&row[:id]>=0
    end
    def write(who,row,**patch)
      return false unless identity==who && state(who)==row
      who[0].instance_variable_set(KEY,row.merge(patch).freeze)
      true
    end
  end
  private_constant :Story
end
