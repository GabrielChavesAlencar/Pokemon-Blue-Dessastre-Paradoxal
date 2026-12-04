# J16.3. Never treats prior preview flags as physical arrival evidence.
module BlueJohtoBlackthornApproach
  PREFIX = "JH_J16_BLACKTHORN_GO".freeze
  KEY = "blackthorn_approach_authored_v1".freeze
  STEPS = ["ice_east", "city", "route45", "route46", "dark_cave"].freeze
  REQUIRES = [nil, "ice_east", "city", "route45", "route45"].freeze
  ISOLATED_SCOPE = "DETACHED_JOHTO_BLACKTHORN_MAP_COPIES_ONLY".freeze
  SIDE_ROLES = ["JOHTO_ROUTE_45", "JOHTO_ROUTE_46", "JOHTO_DARK_CAVE_EAST"].freeze
  SHA256 = /\A[0-9a-f]{64}\z/

  def self.point?(value)
    value.is_a?(Array) && value.size == 2 && value.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.mid?(id)
    id.is_a?(Integer) && (1..999).cover?(id) && !(600..699).cover?(id)
  end

  def self.register(links, isolated_review = nil)
    return register_wires(links, [], nil) if isolated_review.nil?
    return false unless isolated_review.is_a?(Hash) &&
                        isolated_review.keys.sort_by(&:to_s) == %w[copies reviewed_root scope]
    register_isolated(links, isolated_review["scope"], isolated_review["copies"], isolated_review["reviewed_root"])
  end

  # Separate opt-in interface; never infer a game root or accept a numeric
  # override from the ordinary initializer. All protected Kanto IDs remain
  # excluded. The offline ownership verifier supplies the exact map digests.
  def self.register_isolated(links, scope, copies, reviewed_root)
    return false unless scope == ISOLATED_SCOPE && reviewed_root.is_a?(String) && !reviewed_root.empty? &&
                        links.is_a?(Array) && [4, 5].include?(links.size) &&
                        links.all? { |row| row.is_a?(Array) && row.size == 4 &&
                                            row[3].is_a?(Array) && row[3].size == 4 } &&
                        copies.is_a?(Array) && !copies.empty?
    ends = links.map { |row| row[3][0] }
    paired = SIDE_ROLES.zip(ends.drop(2)).to_h
    expected = paired.select { |_role, id| id.is_a?(Integer) && (600..699).cover?(id) }
    return false unless !expected.empty? && copies.size == expected.size && copies.all? { |row|
      row.is_a?(Array) && row.size == 3 && expected.key?(row[0]) && row[1].is_a?(Integer) &&
        expected[row[0]] == row[1] && !(609..621).cover?(row[1]) &&
        row[2].is_a?(String) && SHA256.match?(row[2])
    } && copies.map(&:first).uniq.size == expected.size
    root = File.expand_path(reviewed_root)
    return false unless reviewed_root == root && File.realpath(root) == root &&
                        File.realpath(Dir.pwd) == root && File.basename(File.dirname(root)) == ".blue-work"
    data_dir = File.join(root, "Data")
    return false unless File.lstat(data_dir).directory? && File.realpath(data_dir) == data_dir
    # Encrypted runtime archives could override a loose MapNNN. This review
    # is defined only for a detached unencrypted copy, not for a deployment.
    return false if Dir.children(root).any? { |entry| entry.match?(/\.(?:rgssad|rgss2a|rgss3a)\z/i) }
    require "digest"
    require "digest/sha2"
    return false unless copies.all? { |_role, id, digest| valid_detached_file?(data_dir, id, digest) }
    token = [root.freeze, copies.map { |role, id, digest| [role.dup.freeze, id, digest.dup.freeze].freeze }.freeze].freeze
    register_wires(links, copies.map { |row| row[1] }, token)
  rescue StandardError, LoadError
    false
  end

  def self.valid_detached_file?(data_dir, id, digest)
    path = File.join(data_dir, format("Map%03d.rxdata", id))
    before = File.lstat(path)
    return false unless before.file? && !before.symlink? && before.nlink == 1 && File.realpath(path) == path &&
                        Digest::SHA256.file(path).hexdigest == digest
    after = File.lstat(path)
    after.file? && !after.symlink? && after.nlink == 1 && File.realpath(path) == path &&
      [before.dev, before.ino, before.size, before.mtime] == [after.dev, after.ino, after.size, after.mtime]
  end

  def self.register_wires(links, reviewed_ids, isolated_token)
    admissible = proc { |mid| mid?(mid) || reviewed_ids.include?(mid) }
    return false unless links.is_a?(Array) && [2, 4, 5].include?(links.size) && links.all? { |link|
      link.is_a?(Array) && link.size == 4 && admissible.call(link[0]) && link[1].is_a?(Integer) && link[1].positive? &&
        point?(link[2]) && link[3].is_a?(Array) && link[3].size == 4 &&
        admissible.call(link[3][0]) && point?(link[3][1, 2]) && [2, 4, 6, 8].include?(link[3][3])
    }
    mids = [links[0][0], *links.map { |link| link[3][0] }]
    next_map = [mids[0], mids[1], mids[2], mids[3], mids[3]].first(links.size)
    return false unless mids.uniq.size == mids.size && links.map(&:first) == next_map &&
                        defined?(BlueJohtoIceDepths) && defined?(BlueJohtoBlackthorn) &&
                        defined?(pbRgssExists?) && mids.all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) }
    binding = links.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze
    return @binding == binding && @isolated_binding == isolated_token if @binding
    @binding = binding
    @isolated_binding = isolated_token
    true
  end

  def self.active?
    return false unless @binding &&
                        (!@isolated_binding || File.realpath(Dir.pwd) == @isolated_binding[0])
    !!BlueJohtoIceDepths.depths_completed?
  rescue SystemCallError
    false
  end

  def self.read(flags)
    return nil unless flags.is_a?(Hash)
    return {} unless flags.key?(KEY)
    data = flags[KEY]
    return nil unless data.is_a?(Hash) && data.all? { |key, val| STEPS.first(@binding.size).include?(key) && val == true }
    return nil unless data.keys.all? { |key| req = REQUIRES[STEPS.index(key)]; req.nil? || data[req] == true }
    data
  end

  def self.arrived?
    return false unless active?
    data = read(BlueJohtoBlackthorn.progress)
    !!(data && data["city"])
  end

  def self.city_map?(map_id)
    !!(@binding && @binding[1][3][0] == map_id)
  end

  # Dark Cave's optional R46 mouth may only bind to the exact preceding
  # J16 route. Protected legacy IDs require the reviewed detached bytes.
  def self.route46_map?(map_id)
    return false unless @binding && @binding.size >= 4 && @binding[3][3][0] == map_id
    return true if mid?(map_id)
    return false unless @isolated_binding && File.realpath(Dir.pwd) == @isolated_binding[0]
    row = @isolated_binding[1].find { |role, id, _sha| role == "JOHTO_ROUTE_46" && id == map_id }
    return false unless row
    data_dir = File.join(@isolated_binding[0], "Data")
    return false unless File.lstat(data_dir).directory? && File.realpath(data_dir) == data_dir
    return false if Dir.children(@isolated_binding[0]).any? { |entry| entry.match?(/\.(?:rgssad|rgss2a|rgss3a)\z/i) }
    valid_detached_file?(data_dir, row[1], row[2])
  rescue StandardError, LoadError
    false
  end

  def self.actor?(index)
    place, id, at, _ = @binding[index]
    return false unless $game_map && $game_map.map_id == place && $game_player &&
                        [$game_player.x, $game_player.y] == at
    actor = $game_map.events[id]
    actor && actor.respond_to?(:name) && actor.name == PREFIX + index.to_s && [actor.x, actor.y] == at
  end

  def self.enter(index)
    return false unless active? && index.is_a?(Integer) && index >= 0 && index < @binding.size &&
                        !@transferring && actor?(index)
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    flags = BlueJohtoBlackthorn.progress
    data = read(flags)
    req = REQUIRES[index]
    return false unless data && !flags.frozen? && (req.nil? || data[req]) &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    goal = @binding[index][3]
    reached = false
    @transferring = true
    begin
      pbFadeOutIn do
        next unless active? && actor?(index) && flags.equal?(BlueJohtoBlackthorn.progress)
        BlueRegionTravel.move_to(goal)
        next unless active? && $game_map && $game_player &&
                    [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal &&
                    flags.equal?(BlueJohtoBlackthorn.progress)
        after = read(flags)
        next unless after && !flags.frozen? && (req.nil? || after[req])
        flags[KEY] = after.merge(STEPS[index] => true) unless after[STEPS[index]]
        reached = true
      end
    ensure
      @transferring = false
    end
    reached
  end

  private_class_method :register_wires, :register_isolated, :valid_detached_file?
end
