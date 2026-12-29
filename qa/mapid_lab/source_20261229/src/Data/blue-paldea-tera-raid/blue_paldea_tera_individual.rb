# frozen_string_literal: true
module BluePaldeaTeraRaid
  class IndividualError < StandardError; end
  # Pure, standard/black Paldea base individual fields. No events or native Pokémon writes.
  class BossIndividual
    MASK64=(1<<64)-1
    UINT32=0xFFFFFFFF
    GENDER_THRESHOLDS={31=>12,63=>25,127=>50,191=>75,225=>89}.freeze
    NATURES=%w[Hardy Lonely Brave Adamant Naughty Bold Docile Relaxed Impish Lax Timid Hasty Serious Jolly Naive Modest Mild Quiet Bashful Rash Calm Gentle Sassy Careful Quirky].freeze
    TOX_NATURES=[[3,4,2,8,9,19,22,11,13,14,0,6,24],[1,5,7,10,12,15,16,17,18,20,21,23]].freeze
    STAT_KEYS=%w[HP ATTACK DEFENSE SPEED SPECIAL_ATTACK SPECIAL_DEFENSE].freeze
    # RNG draw IV order differs from stats order.
    IV_DRAW_KEYS=%w[HP ATTACK DEFENSE SPECIAL_ATTACK SPECIAL_DEFENSE SPEED].freeze
    class SeedRandom
      def initialize(seed)
        raise IndividualError,'raid seed must be uint32' unless seed.is_a?(Integer) && seed.between?(0,UINT32)
        @x=seed; @y=0x82A2B175229D6A5B
      end
      def below(n)
        raise IndividualError,'invalid RNG max' unless n.is_a?(Integer) && n>0
        mask=(1<<(n-1).bit_length)-1
        loop do
          a,b=@x,@y
          value=(a+b)&MASK64
          b ^= a
          @x=(((a<<24)|(a>>40))^b^(b<<16))&MASK64
          @y=((b<<37)|(b>>27))&MASK64
          k=value&mask
          return k if k<n
        end
      end
    end
    def self.deepfreeze(x)
      case x
      when Hash then x.each { |k,v| deepfreeze(k);deepfreeze(v) }
      when Array then x.each { |v| deepfreeze(v) }
      end
      x.freeze
    end
    def self.load(path=nil)
      new(Portable.asset(RaidPortableData::BOSS,path,RaidPortableData::BOSS_SHA))
    end
    def initialize(data)
      @data=self.class.deepfreeze(Portable.copy(data))
      raise IndividualError,'data schema/cardinality' unless @data['schema']==1 && @data.fetch('encounters').size==454 && @data.fetch('personal').size==369
      @data.fetch('encounters').each do |id,r|
        p=@data.fetch('personal').fetch(r.fetch('personal_ref'))
        unless id.to_i>0 && r['gender_rule_raw']==0 && r['shiny_policy_raw']==0 &&
            [0,1].include?(r['tera_rule_raw']) && r['ability_policy'].between?(0,4) && r['flawless_ivs'].between?(0,6) &&
            p['base_stats'].size==6 && p['ability_ids'].size==3 &&
            r['battle_evs'].size==6 && r['held_item_id']==0 && r['move_ids'].size==4
          raise IndividualError,'unsupported source field'
        end
      end
    end
    def source(profile)
      id=profile.is_a?(Hash) ? profile.fetch('identifier') : profile
      raise IndividualError,'encounter ID must be Integer' unless id.is_a?(Integer)
      r=@data.fetch('encounters').fetch(id.to_s){raise IndividualError,'unknown raid encounter (no event/DLC)'}
      if profile.is_a?(Hash)
        %w[species_id form battle_level capture_level flawless_ivs ability_policy move_ids].each do |k|
          raise IndividualError,"profile mismatch #{k}" unless profile[k]==r[k]
        end
      end
      r
    end
    def shiny_xor(pid,tid,sid)
      (pid ^ (pid>>16) ^ tid ^ sid)&0xFFFF
    end
    def id16(x)
      raise IndividualError,'trainer TID/SID must be explicit uint16' unless x.is_a?(Integer) && x.between?(0,0xFFFF)
      x
    end
    def size(rng); rng.below(129)+rng.below(128); end
    def gender(ratio,rng)
      case ratio
      when 0 then 0
      when 254 then 1
      when 255 then 2
      else
        threshold=GENDER_THRESHOLDS.fetch(ratio){raise IndividualError,'unsupported gender ratio'}
        rng.below(100)<threshold ? 1 : 0
      end
    end
    def stats(base,ivs,evs,level,nature)
      raise IndividualError,'invalid stats' unless (1..100).cover?(level) && nature.between?(0,24)
      out=6.times.map { |i| ((2*base[i]+ivs[i]+evs[i]/4)*level/100)+5 }
      out[0]+=level+5
      up=nature/5+1; down=nature%5+1
      if up!=down
        out[up]=out[up]*110/100;out[down]=out[down]*90/100
      end
      out
    end
    def exp(level,growth)
      n=level
      case growth
      when 0 then n**3
      when 1
        if n<=50 then n**3*(100-n)/50
        elsif n<=68 then n**3*(150-n)/100
        elsif n<=98 then n**3*((1911-10*n)/3)/500
        else n**3*(160-n)/100 end
      when 2
        if n<=15 then n**3*((n+1)/3+24)/50
        elsif n<=36 then n**3*(n+14)/50
        else n**3*(n/2+32)/50 end
      when 3 then [0,6*n**3/5-15*n*n+100*n-140].max
      when 4 then 4*n**3/5
      when 5 then 5*n**3/4
      else raise IndividualError,'unknown growth curve'
      end
    end
    def individual(profile,seed:)
      row=source(profile)
      id=profile.is_a?(Hash) ? profile['identifier'] : profile
      p=@data.fetch('personal').fetch(row.fetch('personal_ref'))
      rng=SeedRandom.new(seed)
      ec=rng.below(UINT32); fake=rng.below(UINT32); pid=rng.below(UINT32)
      tid=fake&0xFFFF; sid=fake>>16
      xor=shiny_xor(pid,tid,sid); shiny=xor<16
      ivdraw=Array.new(6)
      row['flawless_ivs'].times do
        loop do
          i=rng.below(6)
          next unless ivdraw[i].nil?
          ivdraw[i]=31;break
        end
      end
      ivdraw.map! { |v| v.nil? ? rng.below(32) : v }
      ivs=ivdraw.values_at(0,1,2,5,3,4)
      slot=case row['ability_policy']
      when 0 then rng.below(2)
      when 1 then rng.below(3)
      when 2 then 0
      when 3 then 1
      when 4 then 2
      else raise IndividualError,'unknown ability policy'
      end
      g=gender(p['gender_ratio'],rng)
      nature=if row['species_id']==849
        table=TOX_NATURES.fetch(row['form']) { raise IndividualError,'unknown Toxtricity form' }
        table[rng.below(table.length)]
      else rng.below(25) end
      height=size(rng);weight=size(rng);scale=size(rng)
      tera=SeedRandom.new(seed).below(18)
      lev=row['battle_level']; cap=row['capture_level']
      evs=row['battle_evs']
      bst=p['base_stats']
      self.class.deepfreeze({
        'identifier'=>id,'raid_seed'=>seed,'species_id'=>row['species_id'],'form'=>row['form'],
        'battle_level'=>lev,'capture_level'=>cap,'encryption_constant'=>ec,
        'raw_pid'=>pid,'battle_pid'=>pid,'fake_trainer_id32'=>fake,'fake_tid'=>tid,'fake_sid'=>sid,
        'shiny_policy'=>'random','shiny'=>shiny,'battle_shiny_xor'=>xor,
        'ivs'=>ivs,'iv_draw_order'=>ivdraw,'ivs_by_stat'=>STAT_KEYS.zip(ivs).to_h,
        'flawless_iv_count_min'=>row['flawless_ivs'],
        'ability_policy'=>row['ability_policy'],'ability_slot'=>slot,'ability_number'=>1<<slot,
        'ability_id'=>p['ability_ids'][slot],'ability_name'=>p['ability_names'][slot],
        'gender'=>g,'gender_ratio'=>p['gender_ratio'],'nature'=>nature,'nature_name'=>NATURES[nature],
        'height_scalar'=>height,'weight_scalar'=>weight,'scale'=>scale,
        'tera_type_id'=>tera,'tera_rule_raw'=>row['tera_rule_raw'],'type_ids'=>p['type_ids'],
        'move_ids'=>row['move_ids'],'move_pp'=>row['move_ids'].map{|m|@data.fetch('move_pp').fetch(m.to_s)},
        'held_item_id'=>0,'base_stats'=>bst,'stat_order'=>STAT_KEYS,
        'battle_evs'=>evs,'capture_evs'=>Array.new(6,0),'battle_stats'=>stats(bst,ivs,evs,lev,nature),
        'capture_stats'=>stats(bst,ivs,Array.new(6,0),cap,nature),
        'battle_exp'=>exp(lev,p['growth']),'capture_exp'=>exp(cap,p['growth']),
        'growth_curve_id'=>p['growth'],'base_friendship'=>p['friendship']
      })
    end
    def battle(profile,seed:)
      data=individual(profile,seed:seed)
      self.class.deepfreeze(data.merge('pid'=>data['battle_pid'],'tid'=>data['fake_tid'],'sid'=>data['fake_sid'],
          'level'=>data['battle_level'],'evs'=>data['battle_evs'],'stats'=>data['battle_stats'],'experience'=>data['battle_exp']))
    end
    def capture(profile,seed:,tid:,sid:)
      tid=id16(tid);sid=id16(sid)
      data=individual(profile,seed:seed)
      pid=data['raw_pid']
      current=shiny_xor(pid,tid,sid)<16
      if data['shiny'] && !current
        target_xor=data['battle_shiny_xor']==0 ? 0 : 1
        low=pid&0xFFFF
        pid=((low^tid^sid^target_xor)<<16)|low
      elsif !data['shiny'] && current
        pid ^= 0x10000000
      end
      xor=shiny_xor(pid,tid,sid)
      raise IndividualError,'shiny adaptation invariant' unless (xor<16)==data['shiny']
      self.class.deepfreeze(data.merge('pid'=>pid,'tid'=>tid,'sid'=>sid,'capture_shiny_xor'=>xor,
          'level'=>data['capture_level'],'met_level'=>data['capture_level'],'evs'=>data['capture_evs'],
          'stats'=>data['capture_stats'],'experience'=>data['capture_exp']))
    end
  end
end
