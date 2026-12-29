# frozen_string_literal: true
# Offline factual catalogue and pure registry. No engine/save globals or native item assumptions.

module BluePaldeaTeraRaid
  class CatalogError < StandardError; end
  class MappingError < CatalogError; end
  class RegistryError < CatalogError; end
  module Immutable
    def self.freeze_tree(v)
      case v
      when Hash then v.each { |k, e| freeze_tree(k); freeze_tree(e) }
      when Array then v.each { |e| freeze_tree(e) }
      end
      v.freeze
    end
    def self.copy(v)
      Portable.copy(v)
    end
  end
  class RaidRng
    MASK = (1 << 64) - 1
    def initialize(seed)
      unless seed.is_a?(Integer) && seed.between?(0, 0xFFFFFFFF)
        raise CatalogError, 'raid seed must be uint32'
      end
      @a, @b = seed, 0x82A2B175229D6A5B
    end
    def next64
      a, b = @a, @b
      sum = (a + b) & MASK
      b ^= a
      @a = (((a << 24) | (a >> 40)) ^ b ^ (b << 16)) & MASK
      @b = ((b << 37) | (b >> 27)) & MASK
      sum
    end
    def below(n)
      raise CatalogError, 'invalid RNG bound' unless n.is_a?(Integer) && n > 0 && n <= MASK
      mask = (1 << (n - 1).bit_length) - 1
      loop do
        v = next64 & mask
        return v if v < n
      end
    end
  end

  # Mapping tables supplied and certified by the actual game; unknown or non-usable item
  # must raise instead of silently dropping or replacing any reward.
  class NativeMapping
    def initialize(species:, moves:, items:, types:)
      @species, @moves, @items, @types = species, moves, items, types
    end
    def lookup(map, key, kind)
      value = map[key]
      unless value.is_a?(Symbol) || (kind == 'species' && value.is_a?(Array) &&
                value.length == 2 && value[0].is_a?(Symbol) && value[1].is_a?(Integer))
        raise MappingError, "unverified #{kind} #{key.inspect}"
      end
      value
    end
    def species(id, form)
      mapped=lookup(@species,[id,form],'species')
      if form!=0 && !mapped.is_a?(Array)
        raise MappingError,"explicit native form required for #{id}/#{form}"
      end
      mapped
    end
    def move(id); lookup(@moves, id, 'move'); end
    def item(id); lookup(@items, id, 'item'); end
    def type(id); lookup(@types, id, 'type'); end
    # User-approved functional adaptation: exactly three source-verified placeholders.
    # [species_id, form, action_index, trigger, remaining_pct]; no substitute move.
    APPROVED_EMPTY_SCRIPT_MOVES = {
      5023 => [334, 0, 1, 'hp', 75].freeze,
      5068 => [842, 0, 0, 'time', 85].freeze,
      6028 => [706, 0, 5, 'time', 0].freeze
    }.freeze
    def profile(profile, tera_id:)
      native_species = species(profile.fetch('species_id'), profile.fetch('form'))
      move_ids = profile.fetch('move_ids').reject(&:zero?)
      extras = []
      omitted = []
      seen_indices = {}
      profile.fetch('extra_actions').each do |a|
        index = a.fetch('index')
        unless index.is_a?(Integer) && index.between?(0,5) && !seen_indices.key?(index)
          raise MappingError, "invalid or duplicate raid script index #{index.inspect}"
        end
        seen_indices[index] = true
        if a['kind'] == 'move'
          id = a['move_id']
          if a['malformed_move'] == true
            expected = APPROVED_EMPTY_SCRIPT_MOVES[profile.fetch('identifier')]
            fact = [profile.fetch('species_id'), profile.fetch('form'), index, a['trigger'], a['remaining_pct']]
            unless expected == fact && a['raw_move_id'] == 0 && id.nil? && a['native_move'].nil?
              raise MappingError, "unapproved malformed raid move #{profile['identifier']}/#{index}"
            end
            omitted << a.merge('encounter_id'=>profile.fetch('identifier'),
                'reason'=>'verified_source_empty_move_no_replacement')
          elsif a['malformed_move'] == false && id.is_a?(Integer) && id>0 &&
                a['raw_move_id'] == id && a['native_move'].nil?
            extras << a.merge('native_move'=>move(id))
          else
            raise MappingError, "unverified raid move #{profile['identifier']}/#{index}"
          end
        elsif %w[reset_boss reset_players drain_tera].include?(a['kind']) &&
              a['malformed_move'] == false && a['move_id'].nil? && a['native_move'].nil?
          # Preserve source non-move actions, including stale raw_move_id fields.
          extras << a
        else
          raise MappingError, "unsupported raid action #{profile['identifier']}/#{index}"
        end
      end
      result={ species: native_species, moves: move_ids.map { |m| move(m) },
        actions: extras, tera_type: type(tera_id) }
      # Keep unaffected profile API/outputs unchanged; callers may fetch default [].
      result[:omitted_unresolved_actions] = omitted unless omitted.empty?
      result
    rescue KeyError => error
      raise MappingError, "missing raid mapping field #{error.key.inspect}"
    end
    def ledger(rows)
      # Resolve every entry before any native grant. No writes here.
      rows.map { |row| row.merge('native_item' => item(row.fetch('item_id'))) }
    end
  end

  class Catalog
    VERSIONS = %w[scarlet violet].freeze
    RATE_TOTAL = {'scarlet' => [5800,5300,7400,8800,9100,6500],
                  'violet' => [5800,5300,7400,8700,9100,6500]}.freeze
    # Inclusive threshold convention documented by native-data investigation, not an approximation.
    STAR_CEILINGS = [[80,100], [30,70,100], [20,40,70,100],
                     [nil,nil,40,75,100], [nil,nil,30,70,100]].freeze
    REWARD_COUNTS = [[4,5,6,7,8],[4,5,6,7,8],[5,6,7,8,9],
                     [5,6,7,8,9],[6,7,8,9,10],[7,8,9,10,11]].freeze
    SHARD_IDS = [1862,1868,1871,1869,1870,1874,1873,1875,1878,
                 1863,1864,1866,1865,1872,1867,1876,1877,1879].freeze
    TERA_TYPES = %w[NORMAL FIGHTING FLYING POISON GROUND ROCK BUG GHOST STEEL FIRE WATER GRASS ELECTRIC PSYCHIC ICE DRAGON DARK FAIRY].freeze
    LP = [500,700,1000,1200,1600,1800].freeze
    def self.load(path=nil)
      new(Portable.asset(RaidPortableData::CATALOG,path,RaidPortableData::CATALOG_SHA))
    end
    def initialize(data)
      @data = Immutable.freeze_tree(Immutable.copy(data))
      raise CatalogError, 'catalog schema' unless @data['schema'] == 1
      @profiles = {}
      @data.fetch('profiles').each do |p|
        id=p.fetch('identifier')
        raise CatalogError, 'duplicate encounter' if @profiles.key?(id)
        @profiles[id]=p
        unless p.fetch('tera_rule') == 'any_18' && p.fetch('tera_rule_romfs_raw').between?(0,1)
          raise CatalogError,'unknown Tera rule'
        end
        %w[fixed lottery].each { |k| @data.fetch(k).fetch(p.fetch("#{k}_reward_id")) }
      end
      raise CatalogError, 'catalog size' unless @profiles.size == 454
      VERSIONS.each do |version|
        (1..6).each do |star|
          cursor=0
          pool(star,version).sort_by { |p| p['rate_min'][version] }.each do |p|
            raise CatalogError,'weight gap/overlap' unless p['rate_min'][version] == cursor
            cursor += p['rate']
          end
          raise CatalogError,'weight total' unless cursor == RATE_TOTAL[version][star-1]
        end
      end
      @profiles.freeze
    end
    def profile(id)
      @profiles.fetch(id) { raise CatalogError,"unknown encounter #{id.inspect}" }
    end
    def pool(star,version)
      version=version.to_s
      raise CatalogError, 'unknown version/star' unless VERSIONS.include?(version) && (1..6).cover?(star) && star.is_a?(Integer)
      @profiles.values.select { |p| p['stars']==star && p['rate_min'][version]>=0 && p['rate']>0 }.freeze
    end
    def tera_type(seed, id)
      profile(id)
      RaidRng.new(seed).below(18)
    end
    def select(seed, version:, stage:, black: false)
      version=version.to_s
      raise CatalogError,'unknown stage/version' unless VERSIONS.include?(version) && stage.is_a?(Integer) && stage.between?(0,4)
      rng=RaidRng.new(seed)
      if black
        raise CatalogError, 'black crystal locked' unless stage==4
        star=6
      else
        roll=rng.below(100)
        star=STAR_CEILINGS[stage].index { |ceil| ceil && roll<=ceil } + 1
      end
      position=rng.below(RATE_TOTAL[version][star-1])
      pool(star,version).find { |p| low=p['rate_min'][version]; position>=low && position<low+p['rate'] } ||
        raise(CatalogError,'no weighted encounter')
    end
    def rewards(encounter_id,seed,guest:false,raid_power:0,glimmering_charm:false)
      p=profile(encounter_id)
      raise CatalogError,'guest must be boolean' unless guest==true || guest==false
      unless raid_power.is_a?(Integer) && raid_power.between?(0,3) && [true,false].include?(glimmering_charm)
        raise CatalogError,'invalid verified bonus inputs'
      end
      gem=tera_type(seed, encounter_id)
      output=[]
      add=lambda do |entry, source, subject|
        raise CatalogError,'unsupported reward subject' unless [0,1,2].include?(subject)
        next if (guest && subject==1) || (!guest && subject==2)
        item=entry.fetch('item')
        category=entry.fetch('category')
        if item==0
          item=case category
          when 1 then @data.fetch('materials').fetch(p['species_id'].to_s) { raise MappingError,'no original material ID' }
          when 2 then SHARD_IDS.fetch(gem)
          else raise MappingError,'unsupported dynamic reward category'
          end
        elsif category!=0
          raise CatalogError,'unexpected explicit dynamic reward'
        end
        qty=entry.fetch('amount')
        raise CatalogError,'invalid reward' unless qty.is_a?(Integer) && qty>0 && item.is_a?(Integer) && item>0
        output << {'item_id'=>item,'quantity'=>qty,'rare'=>entry.fetch('rare',0),'subject'=>subject,'source'=>source}
      end
      fixed=@data.fetch('fixed').fetch(p['fixed_reward_id'])
      fixed.each { |e| add.call(e,'fixed',e.fetch('subject')) }
      table=@data.fetch('lottery').fetch(p['lottery_reward_id'])
      total=table.sum { |e| e.fetch('probability') }
      raise CatalogError,'invalid lottery table' unless total>0
      rng=RaidRng.new(seed)
      roll=rng.below(100)
      col=[10,40,70,90].count { |edge| roll>=edge }
      count=REWARD_COUNTS[p['stars']-1][col]
      (count+raid_power).times do |draw_index|
        value=rng.below(total)
        entry=table.find do |e|
          w=e.fetch('probability')
          hit=value<w
          value-=w unless hit
          hit
        end
        raise CatalogError,'lottery gap' unless entry
        add.call(entry,draw_index<count ? 'lottery' : 'raid_power',0)
      end
      if glimmering_charm
        bonus=[0,0,2,5,10,12][p['stars']-1]
        output << {'item_id'=>SHARD_IDS[gem],'quantity'=>bonus,'rare'=>0,'subject'=>0,'source'=>'glimmering_charm'} if bonus>0
      end
      Immutable.freeze_tree(output)
    end
    def lp(star)
      raise CatalogError,'unknown star' unless star.is_a?(Integer) && star.between?(1,6)
      LP[star-1]
    end
  end

  # Pure state transitions. Caller owns persistence and atomic native grant of ledger + clear.
  class DailyRegistry
    MAX_ACTIVE = 72
    # 3 and 6 gym badges; credits; academy tournament and 10 eligible wins after investigation.
    def self.stage(badges:, credits:, ace_tournament:, eligible_wins:)
      unless badges.is_a?(Integer) && badges.between?(0,8) && [true,false].include?(credits) &&
          [true,false].include?(ace_tournament) && eligible_wins.is_a?(Integer) && eligible_wins>=0
        raise RegistryError,'invalid progression'
      end
      return 4 if credits && ace_tournament && eligible_wins>=10
      return 3 if credits
      return 2 if badges>=6
      return 1 if badges>=3
      0
    end
    def initialize(catalog)
      @catalog=catalog
    end
    def date(day)
      raise RegistryError,'day must be local ISO YYYY-MM-DD' unless day.is_a?(String) && day.match?(/\A\d{4}-\d{2}-\d{2}\z/)
      d=Portable::Day.parse(day)
      raise RegistryError,'date mismatch' unless d.iso8601==day
      d
    rescue ArgumentError
      raise RegistryError,'invalid day'
    end
    def seed32(*parts)
      Portable.sha256(Portable.json(parts)).unpack1('L<')
    end
    def anchors_checked(anchors,active_count)
      raise RegistryError,'anchors must be array' unless anchors.is_a?(Array)
      checked=anchors.map do |a|
        raise RegistryError,'invalid anchor' unless a.is_a?(Hash)
        id=a.fetch('id'); map=a.fetch('map_id'); x=a.fetch('x'); y=a.fetch('y')
        unless id.is_a?(String) && !id.empty? && [map,x,y].all? { |v| v.is_a?(Integer) } &&
               map>0 && x>=0 && y>=0
          raise RegistryError,'invalid anchor ID/position'
        end
        {'id'=>id,'map_id'=>map,'x'=>x,'y'=>y}
      end
      raise RegistryError,'duplicate anchor' unless checked.map { |a| a['id'] }.uniq.size==checked.size &&
        checked.map { |a| [a['map_id'],a['x'],a['y']] }.uniq.size==checked.size
      unless active_count.is_a?(Integer) && active_count.between?(1,MAX_ACTIVE) && active_count<checked.size
        raise RegistryError,'active count must be a strict subset of eligible anchors, 1..72'
      end
      checked.sort_by { |a| a['id'] }
    rescue KeyError
      raise RegistryError,'anchor missing field'
    end
    # Deterministic day-specific subset by rotating a per-save seeded permutation. No repeated
    # entire subset on adjacent days (coprime nonzero step), no global timer/clock reads.
    def preview(day:,save_seed:,anchors:,active_count:,version:,badges:,credits:,ace_tournament:,state:nil)
      d=date(day)
      raise RegistryError,'save seed must be uint32' unless save_seed.is_a?(Integer) && save_seed.between?(0,0xFFFFFFFF)
      version=version.to_s
      raise RegistryError,'unknown version' unless Catalog::VERSIONS.include?(version)
      previous=state && Immutable.copy(state)
      if previous
        validate_state(previous)
        raise RegistryError,'save seed/version changed' unless previous['save_seed']==save_seed && previous['version']==version
        raise RegistryError,'date rollback blocked' if d<date(previous.fetch('day'))
        return Immutable.freeze_tree(previous) if previous['day']==day
      end
      wins=previous ? previous.fetch('eligible_wins') : 0
      stage=self.class.stage(badges:badges,credits:credits,ace_tournament:ace_tournament,eligible_wins:wins)
      all=anchors_checked(anchors,active_count)
      all.sort_by! { |a| [seed32('placement',save_seed,a['id']),a['id']] }
      n=all.size
      step=seed32('step',save_seed)%(n-1)+1
      step=step%(n-1)+1 until step.gcd(n)==1
      start=(d.jd*step+seed32('offset',save_seed))%n
      selection=all.rotate(start).first(active_count)
      black_index=stage==4 ? seed32('black',save_seed,day)%active_count : nil
      dens=selection.each_with_index.map do |a,i|
        seed=seed32('raid',save_seed,day,a['id'])
        black=i==black_index
        p=@catalog.select(seed,version:version,stage:stage,black:black)
        a.merge('seed'=>seed,'encounter_id'=>p['identifier'],'star'=>p['stars'],'black'=>black,
                'tera_type_id'=>@catalog.tera_type(seed,p['identifier']),'cleared'=>false,'lp_claimed'=>false)
      end
      # Caller commits this value only on explicit daily initialization/refresh.
      Immutable.freeze_tree({'schema'=>1,'save_seed'=>save_seed,'version'=>version,'day'=>day,
        'stage'=>stage,'eligible_wins'=>wins,'dens'=>dens})
    end
    def validate_state(state)
      raise RegistryError,'invalid registry state' unless state.is_a?(Hash) && state['schema']==1 &&
        state['save_seed'].is_a?(Integer) && state['save_seed'].between?(0,0xFFFFFFFF) &&
        Catalog::VERSIONS.include?(state['version']) && state['stage'].is_a?(Integer) && state['stage'].between?(0,4) &&
        state['eligible_wins'].is_a?(Integer) && state['eligible_wins']>=0
      date(state['day'])
      dens=state['dens']
      raise RegistryError,'invalid dens' unless dens.is_a?(Array) && dens.size.between?(1,MAX_ACTIVE) &&
        dens.map { |r| r['id'] }.uniq.size==dens.size
      black=0
      dens.each do |r|
        id=r.fetch('id'); seed=r.fetch('seed')
        raise RegistryError,'invalid clear flag or seed' unless [true,false].include?(r['cleared']) &&
          [true,false].include?(r['black']) && [true,false].include?(r['lp_claimed']) && seed==seed32('raid',state['save_seed'],state['day'],id)
        p=@catalog.select(seed,version:state['version'],stage:state['stage'],black:r['black'])
        raise RegistryError,'invalid encounter' unless p['identifier']==r['encounter_id'] &&
          p['stars']==r['star'] && r['tera_type_id']==@catalog.tera_type(seed,p['identifier'])
        black+=1 if r['black']
      end
      raise RegistryError,'invalid black count' unless black==(state['stage']==4 ? 1 : 0)
      true
    rescue KeyError
      raise RegistryError,'missing registry field'
    end
    def active(state,map_id:nil)
      validate_state(state)
      Immutable.freeze_tree(Immutable.copy(state['dens'].select { |r| !r['cleared'] && (!map_id || r['map_id']==map_id) }))
    end
    # LP is first crystal access, not battle victory. Optional transaction kept separate.
    def claim_access(state,day:,den_id:)
      validate_state(state)
      date(day)
      raise RegistryError,'stale day' unless day==state['day']
      copy=Immutable.copy(state)
      den=copy['dens'].find { |r| r['id']==den_id }
      raise RegistryError,'unknown den' unless den
      return [Immutable.freeze_tree(copy),nil] if den['lp_claimed'] || den['cleared']
      den['lp_claimed']=true
      receipt={'transaction_id'=>Portable.sha256_hex(Portable.json(['lp',state['save_seed'],day,den_id,den['seed']])),
        'day'=>day,'den_id'=>den_id,'lp'=>@catalog.lp(den['star'])}
      [Immutable.freeze_tree(copy),Immutable.freeze_tree(receipt)]
    end
    def mark_clear(state,day:,den_id:,victory:,post_tournament:,raid_power:0,glimmering_charm:false)
      validate_state(state)
      date(day)
      raise RegistryError,'stale day' unless day==state['day']
      raise RegistryError,'invalid outcome' unless [true,false].include?(victory) && [true,false].include?(post_tournament)
      copy=Immutable.copy(state)
      den=copy['dens'].find { |r| r['id']==den_id }
      raise RegistryError,'unknown den' unless den
      return [Immutable.freeze_tree(copy),nil] if !victory || den['cleared']
      ledger=@catalog.rewards(den['encounter_id'],den['seed'],raid_power:raid_power,glimmering_charm:glimmering_charm)
      den['cleared']=true
      copy['eligible_wins']+=1 if post_tournament && state['stage']>=3 && [4,5].include?(den['star'])
      receipt={'transaction_id'=>Portable.sha256_hex(Portable.json([state['save_seed'],day,den_id,den['seed']])),
        'day'=>day,'den_id'=>den_id,'encounter_id'=>den['encounter_id'],'seed'=>den['seed'],'ledger'=>ledger}
      [Immutable.freeze_tree(copy),Immutable.freeze_tree(receipt)]
    end
  end
end
